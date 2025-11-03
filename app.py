import difflib
import os
import sqlite3
import threading
import time
from collections import deque
from datetime import datetime

from flask import (Flask, flash, g, jsonify, redirect, render_template,
                   request, url_for, current_app)
from flask_login import (LoginManager, UserMixin, current_user, login_required,
                         login_user, logout_user)
from flask_socketio import SocketIO, emit
from werkzeug.security import check_password_hash, generate_password_hash


DB_FILENAME = "collabdocs.db"
login_manager = LoginManager()
socketio = SocketIO(manage_session=False, async_mode="threading")


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(_):
    db = g.pop("db", None)
    if db is not None:
        db.close()


class User(UserMixin):
    def __init__(self, user_id, username, password_hash):
        self.id = str(user_id)
        self.username = username
        self.password_hash = password_hash

    @staticmethod
    def from_row(row):
        if row is None:
            return None
        return User(row["id"], row["username"], row["password_hash"])


class CollaborationState:
    def __init__(self):
        self.document = {"content": "", "timestamp": 0.0, "version": 0}
        self.lock = threading.Lock()
        self.recent_updates = deque(maxlen=50)
        self.presence_by_sid = {}


def init_db(app):
    database_path = app.config["DATABASE"]
    os.makedirs(os.path.dirname(database_path), exist_ok=True)
    with sqlite3.connect(database_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            );
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS versions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                username TEXT,
                timestamp REAL,
                summary TEXT,
                content TEXT,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );
            """
        )
        conn.commit()


@login_manager.user_loader
def load_user(user_id):
    db = get_db()
    row = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return User.from_row(row)


def fetch_recent_versions(limit=10):
    db = get_db()
    rows = db.execute(
        "SELECT username, timestamp, summary FROM versions ORDER BY timestamp DESC LIMIT ?",
        (limit,),
    ).fetchall()
    results = []
    for row in rows:
        ts = datetime.fromtimestamp(row["timestamp"]).isoformat(sep=" ", timespec="seconds")
        results.append({
            "username": row["username"],
            "timestamp": ts,
            "summary": row["summary"],
        })
    return results


def summarize_diff(previous, new):
    if previous == new:
        return "No changes"
    diff = difflib.unified_diff(
        previous.splitlines(),
        new.splitlines(),
        fromfile="previous",
        tofile="current",
        lineterm="",
        n=2,
    )
    lines = list(diff)
    if lines:
        summary = "\n".join(lines[:6])
        return summary[:240]
    delta = len(new) - len(previous)
    return f"Changed length by {delta} characters"


def register_user(username, password):
    db = get_db()
    try:
        db.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, generate_password_hash(password)),
        )
        db.commit()
        return True, None
    except sqlite3.IntegrityError:
        return False, "Username already exists"


def authenticate_user(username, password):
    db = get_db()
    row = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    user = User.from_row(row)
    if user and check_password_hash(user.password_hash, password):
        return user
    return None


def store_version(user, summary, content, timestamp):
    db = get_db()
    db.execute(
        "INSERT INTO versions (user_id, username, timestamp, summary, content) VALUES (?, ?, ?, ?, ?)",
        (int(user.id), user.username, timestamp, summary, content),
    )
    db.execute(
        "DELETE FROM versions WHERE id NOT IN (SELECT id FROM versions ORDER BY timestamp DESC LIMIT 10)"
    )
    db.commit()


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("COLLABDOCS_SECRET", "dev-secret"),
        DATABASE=os.path.join(app.instance_path, DB_FILENAME),
    )

    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)

    app.collaboration_state = CollaborationState()

    app.teardown_appcontext(close_db)

    login_manager.init_app(app)
    login_manager.login_view = "index"

    socketio.init_app(app, cors_allowed_origins="*")

    init_db(app)

    @app.route("/", methods=["GET"])
    def index():
        history = []
        if current_user.is_authenticated:
            history = fetch_recent_versions()
        return render_template("index.html", history=history)

    @app.route("/register", methods=["POST"])
    def register():
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password:
            flash("Username and password are required", "error")
            return redirect(url_for("index"))
        success, error = register_user(username, password)
        if not success:
            flash(error, "error")
            return redirect(url_for("index"))
        flash("Registration successful. Please log in.", "success")
        return redirect(url_for("index"))

    @app.route("/login", methods=["POST"])
    def login():
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = authenticate_user(username, password)
        if user is None:
            flash("Invalid credentials", "error")
            return redirect(url_for("index"))
        login_user(user)
        flash("Logged in successfully", "success")
        return redirect(url_for("index"))

    @app.route("/logout", methods=["POST"])
    @login_required
    def logout():
        logout_user()
        flash("Logged out", "success")
        return redirect(url_for("index"))

    @app.route("/history", methods=["GET"])
    @login_required
    def history():
        versions = fetch_recent_versions()
        return jsonify({"versions": versions})

    register_socket_handlers(app)

    return app


def register_socket_handlers(app):
    @socketio.on("connect")
    def on_connect():
        if not current_user.is_authenticated:
            raise ConnectionRefusedError("unauthorized")
        state = app.collaboration_state
        with state.lock:
            state.presence_by_sid[request.sid] = current_user.get_id()
            presence_count = len(state.presence_by_sid)
            document_snapshot = dict(state.document)
        emit(
            "document_state",
            {
                "content": document_snapshot["content"],
                "timestamp": document_snapshot["timestamp"],
            },
        )
        emit("presence", {"count": presence_count}, broadcast=True)
        emit("version_history", {"versions": fetch_recent_versions()})

    @socketio.on("disconnect")
    def on_disconnect():
        state = app.collaboration_state
        with state.lock:
            state.presence_by_sid.pop(request.sid, None)
            presence_count = len(state.presence_by_sid)
        emit("presence", {"count": presence_count}, broadcast=True)

    @socketio.on("document_update")
    def on_document_update(payload):
        if not current_user.is_authenticated:
            return
        content = payload.get("content", "")
        timestamp = float(payload.get("timestamp", time.time()))
        selection = payload.get("selection") or {}
        start = int(selection.get("start", 0))
        end = int(selection.get("end", 0))
        if start > end:
            start, end = end, start
        state = app.collaboration_state
        now = time.time()
        conflicts = []
        with state.lock:
            # Detect conflicts with recent updates from other users
            for update in list(state.recent_updates):
                if update["user"] != current_user.username and now - update["timestamp"] < 1.2:
                    if ranges_overlap(update["start"], update["end"], start, end):
                        conflicts.append({
                            "start": max(start, update["start"]),
                            "end": min(end, update["end"]),
                            "users": sorted({current_user.username, update["user"]}),
                            "timestamp": datetime.utcnow().isoformat(timespec="seconds"),
                        })
            state.recent_updates.append(
                {
                    "user": current_user.username,
                    "start": start,
                    "end": end,
                    "timestamp": now,
                }
            )

            if timestamp >= state.document["timestamp"]:
                previous_content = state.document["content"]
                state.document["content"] = content
                state.document["timestamp"] = timestamp
                state.document["version"] += 1
                summary = summarize_diff(previous_content, content)
                store_version(current_user, summary, content, timestamp)
                emit(
                    "document_update",
                    {
                        "content": content,
                        "timestamp": timestamp,
                        "user": current_user.username,
                        "version": state.document["version"],
                    },
                    broadcast=True,
                )
                emit("version_history", {"versions": fetch_recent_versions()}, broadcast=True)
            else:
                # Send authoritative state back to requester
                emit(
                    "document_state",
                    {
                        "content": state.document["content"],
                        "timestamp": state.document["timestamp"],
                    },
                )
        if conflicts:
            emit("conflict", {"conflicts": conflicts}, broadcast=True)


def ranges_overlap(a_start, a_end, b_start, b_end):
    if a_start == a_end or b_start == b_end:
        return False
    return max(a_start, b_start) < min(a_end, b_end)


app = create_app()


if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
