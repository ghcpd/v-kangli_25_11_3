import os
import sqlite3
import threading
import time
from datetime import datetime
import difflib

from flask import Flask, flash, g, redirect, render_template, request, url_for, current_app, jsonify
from flask_login import (LoginManager, UserMixin, current_user, login_required,
                         login_user, logout_user)
from flask_socketio import SocketIO, emit
from werkzeug.security import check_password_hash, generate_password_hash

# SocketIO instance is created globally so event handlers can be registered once.
socketio = SocketIO(cors_allowed_origins="*", manage_session=False)
login_manager = LoginManager()
login_manager.login_view = "index"

# Shared in-memory collaborative state.
state_lock = threading.Lock()
DOCUMENT_STATE = {
    "content": "",
    "version": 0,
    "last_write": 0.0,
    "last_editor": None,
    "last_span": (0, 0),
}
VERSION_HISTORY = []
CONFLICT_LOG = []
CONNECTED_USERS = {}
MAX_HISTORY = 10
CONFLICT_WINDOW_SECONDS = 2.0
MAX_CONFLICT_LOG = 20


class User(UserMixin):
    """Simple user model backed by SQLite."""

    def __init__(self, user_id: int, username: str, password_hash: str) -> None:
        self.id = user_id
        self.username = username
        self.password_hash = password_hash


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-secret"),
        DATABASE=os.environ.get(
            "COLLABDOCS_DB", os.path.join(app.instance_path, "collabdocs.db")
        ),
    )

    if test_config:
        app.config.update(test_config)

    # Ensure instance folder exists for SQLite database.
    os.makedirs(app.instance_path, exist_ok=True)

    @app.before_request
    def ensure_db():
        # Lazy-init database so tests can supply alternative paths.
        init_db()

    register_db_handlers(app)
    login_manager.init_app(app)
    socketio.init_app(app, cors_allowed_origins="*", manage_session=False)

    register_routes(app)

    return app


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"], detect_types=sqlite3.PARSE_DECLTYPES)
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(_=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def register_db_handlers(app: Flask) -> None:
    app.teardown_appcontext(close_db)


def init_db() -> None:
    db = get_db()
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
        """
    )
    db.commit()


@login_manager.user_loader
def load_user(user_id: str) -> User | None:
    db = get_db()
    row = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if row:
        return User(row["id"], row["username"], row["password_hash"])
    return None


@login_manager.request_loader
def load_user_from_request(req):
    # SocketIO fallbacks rely on session cookies, so we do not support token auth here.
    return None


def find_user_by_username(username: str) -> User | None:
    db = get_db()
    row = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    if row:
        return User(row["id"], row["username"], row["password_hash"])
    return None


def register_routes(app: Flask) -> None:
    @app.get("/")
    def index():
        if not current_user.is_authenticated:
            return render_template("index.html", authenticated=False)
        with state_lock:
            content = DOCUMENT_STATE["content"]
            version = DOCUMENT_STATE["version"]
            history_snapshot = list(VERSION_HISTORY)
        return render_template(
            "index.html",
            authenticated=True,
            username=current_user.username,
            document_content=content,
            document_version=version,
            history=history_snapshot,
        )

    @app.post("/register")
    def register_user():
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password:
            flash("Username and password are required.")
            return redirect(url_for("index"))
        if find_user_by_username(username):
            flash("Username already exists.")
            return redirect(url_for("index"))
        password_hash = generate_password_hash(password)
        db = get_db()
        db.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, password_hash),
        )
        db.commit()
        flash("Registration successful. Please log in.")
        return redirect(url_for("index"))

    @app.post("/login")
    def login_view():
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = find_user_by_username(username)
        if not user or not check_password_hash(user.password_hash, password):
            flash("Invalid credentials.")
            return redirect(url_for("index"))
        login_user(user)
        flash("Logged in successfully.")
        return redirect(url_for("index"))

    @app.post("/logout")
    @login_required
    def logout_view():
        logout_user()
        flash("Logged out.")
        return redirect(url_for("index"))

    @app.get("/api/versions")
    @login_required
    def api_versions():
        with state_lock:
            history_snapshot = list(VERSION_HISTORY)
        return jsonify(history_snapshot)

    @app.get("/api/conflicts")
    @login_required
    def api_conflicts():
        with state_lock:
            conflicts_snapshot = list(CONFLICT_LOG)
        return jsonify(conflicts_snapshot)


def summarize_change(previous: str, updated: str) -> str:
    if previous == updated:
        return "No change"
    diff = difflib.unified_diff(
        previous.splitlines(),
        updated.splitlines(),
        lineterm="",
    )
    summary_lines = []
    for line in diff:
        if line.startswith(("---", "+++", "@@")):
            continue
        summary_lines.append(line)
        if len(summary_lines) >= 4:
            break
    if summary_lines:
        return "; ".join(summary_lines)
    if len(updated) > len(previous):
        return "Added content"
    if len(updated) < len(previous):
        return "Removed content"
    return "Modified content"


def spans_overlap(span_a: tuple[int, int], span_b: tuple[int, int]) -> bool:
    a_start, a_end = span_a
    b_start, b_end = span_b
    return max(a_start, b_start) <= min(a_end, b_end)


def detect_change_span(previous: str, updated: str) -> tuple[int, int]:
    if previous == updated:
        return (0, 0)
    matcher = difflib.SequenceMatcher(None, previous, updated)
    start = len(updated)
    end = 0
    for tag, _, _, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        start = min(start, j1)
        end = max(end, j2)
    if start == len(updated) and end == 0:
        return (0, len(updated))
    return (start, max(start, end))


def build_history_entry(editor: str, summary: str) -> dict:
    return {
        "version": DOCUMENT_STATE["version"],
        "editor": editor,
        "timestamp": datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "summary": summary,
    }


@socketio.on("connect")
def handle_connect(auth=None):
    if not current_user.is_authenticated:
        return False
    CONNECTED_USERS[request.sid] = current_user.username
    emit_online_users()
    with state_lock:
        emit(
            "document_update",
            {
                "content": DOCUMENT_STATE["content"],
                "version": DOCUMENT_STATE["version"],
                "editor": None,
            },
        )
        emit("version_history", list(VERSION_HISTORY))


@socketio.on("disconnect")
def handle_disconnect():
    CONNECTED_USERS.pop(request.sid, None)
    emit_online_users()


@socketio.on("request_state")
def handle_request_state():
    with state_lock:
        emit(
            "document_update",
            {
                "content": DOCUMENT_STATE["content"],
                "version": DOCUMENT_STATE["version"],
                "editor": None,
            },
        )
        emit("version_history", list(VERSION_HISTORY))


@socketio.on("client_update")
def handle_client_update(payload):
    editor = CONNECTED_USERS.get(request.sid)
    if not editor:
        return
    content = payload.get("content", "") if isinstance(payload, dict) else ""
    cursor_start = int(payload.get("cursorStart", 0) or 0)
    cursor_end = int(payload.get("cursorEnd", cursor_start) or cursor_start)
    if cursor_end < cursor_start:
        cursor_start, cursor_end = cursor_end, cursor_start

    server_time = time.time()
    conflict_payload = None

    with state_lock:
        previous_content = DOCUMENT_STATE["content"]
        previous_span = DOCUMENT_STATE.get("last_span", (0, 0))
        previous_editor = DOCUMENT_STATE.get("last_editor")
        previous_write = DOCUMENT_STATE.get("last_write", 0.0)

        change_span = detect_change_span(previous_content, content)
        DOCUMENT_STATE["content"] = content
        DOCUMENT_STATE["version"] += 1
        DOCUMENT_STATE["last_write"] = server_time
        DOCUMENT_STATE["last_editor"] = editor
        DOCUMENT_STATE["last_span"] = change_span

        summary = summarize_change(previous_content, content)
        VERSION_HISTORY.append(build_history_entry(editor, summary))
        if len(VERSION_HISTORY) > MAX_HISTORY:
            del VERSION_HISTORY[:-MAX_HISTORY]

        if (
            previous_editor
            and previous_editor != editor
            and server_time - previous_write <= CONFLICT_WINDOW_SECONDS
        ):
            doc_len = len(content)
            cursor_span = (
                max(0, min(cursor_start, doc_len)),
                max(0, min(cursor_end, doc_len)),
            )
            if spans_overlap(change_span, previous_span) or spans_overlap(change_span, cursor_span):
                merged_start = min(change_span[0], previous_span[0], cursor_span[0])
                merged_end = max(change_span[1], previous_span[1], cursor_span[1])
                conflict_payload = {
                    "section": [merged_start, merged_end],
                    "users": sorted({previous_editor, editor}),
                }
                CONFLICT_LOG.append(
                    {
                        "users": conflict_payload["users"],
                        "section": conflict_payload["section"],
                        "timestamp": datetime.utcnow().isoformat(timespec="seconds") + "Z",
                    }
                )
                if len(CONFLICT_LOG) > MAX_CONFLICT_LOG:
                    del CONFLICT_LOG[:-MAX_CONFLICT_LOG]

    socketio.emit(
        "document_update",
        {
            "content": content,
            "version": DOCUMENT_STATE["version"],
            "editor": editor,
        },
    )
    socketio.emit("version_history", list(VERSION_HISTORY))

    if conflict_payload:
        socketio.emit("conflict_detected", conflict_payload)


def emit_online_users():
    socketio.emit("online_users", {"count": len(CONNECTED_USERS)})


def reset_state() -> None:
    with state_lock:
        DOCUMENT_STATE.update(
            {
                "content": "",
                "version": 0,
                "last_write": 0.0,
                "last_editor": None,
                "last_span": (0, 0),
            }
        )
        VERSION_HISTORY.clear()
        CONFLICT_LOG.clear()
    CONNECTED_USERS.clear()


app = create_app()


if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
