import os
import difflib
from collections import deque
from datetime import datetime, timedelta
from threading import Lock

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    jsonify,
)
from flask_login import (
    LoginManager,
    UserMixin,
    login_user,
    logout_user,
    login_required,
    current_user,
)
from flask_socketio import SocketIO, emit, join_room, leave_room
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import select


BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("COLLABDOCS_SECRET", "devsecret-change-me")
app.config["SQLALCHEMY_DATABASE_URI"] = (
    os.environ.get("DATABASE_URL") or f"sqlite:///{os.path.join(BASE_DIR, 'collabdocs.db')}"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SESSION_COOKIE_NAME"] = "collabdocs_session"

socketio = SocketIO(app, cors_allowed_origins="*", manage_session=False, async_mode="threading")
db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"

doc_lock = Lock()
presence_lock = Lock()
recent_updates = deque(maxlen=50)
online_users = {}


class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)


class DocumentState(db.Model):
    __tablename__ = "document_state"

    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False, default="")
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    version = db.Column(db.Integer, default=0, nullable=False)


class DocumentVersion(db.Model):
    __tablename__ = "document_version"

    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey("document_state.id"), nullable=False)
    editor_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    summary = db.Column(db.String(255), nullable=False)
    diff = db.Column(db.Text, nullable=False)
    content = db.Column(db.Text, nullable=False)

    editor = db.relationship("User", backref="edits")
    document = db.relationship("DocumentState", backref="versions")


@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None


def init_db():
    db.create_all()
    ensure_document()


def ensure_document() -> DocumentState:
    document = DocumentState.query.first()
    if document is None:
        document = DocumentState(content="", version=0)
        db.session.add(document)
        db.session.commit()
    return document


@app.route("/")
@login_required
def index():
    document = ensure_document()
    versions = (
        DocumentVersion.query.filter_by(document_id=document.id)
        .order_by(DocumentVersion.timestamp.desc())
        .limit(10)
        .all()
    )
    return render_template(
        "index.html",
        username=current_user.username,
        initial_content=document.content,
        version=document.version,
        versions=versions,
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for("index"))
        flash("Invalid credentials. Please try again.")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password:
            flash("Username and password are required.")
            return render_template("register.html")

        if User.query.filter_by(username=username).first():
            flash("Username already taken.")
            return render_template("register.html")

        user = User(username=username)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        return redirect(url_for("index"))
    return render_template("register.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


@app.route("/history")
@login_required
def history():
    document = ensure_document()
    versions = (
        DocumentVersion.query.filter_by(document_id=document.id)
        .order_by(DocumentVersion.timestamp.desc())
        .limit(10)
        .all()
    )
    payload = [
        {
            "id": version.id,
            "timestamp": version.timestamp.isoformat(),
            "editor": version.editor.username,
            "summary": version.summary,
            "diff": version.diff,
        }
        for version in versions
    ]
    return jsonify(payload)


def build_diff_summary(previous: str, updated: str) -> tuple[str, str]:
    previous_lines = previous.splitlines()
    updated_lines = updated.splitlines()
    diff_lines = list(
        difflib.unified_diff(
            previous_lines,
            updated_lines,
            fromfile="previous",
            tofile="updated",
            lineterm="",
            n=3,
        )
    )
    diff_text = "\n".join(diff_lines)
    if not diff_text:
        diff_text = "(No changes)"
    summary = diff_text[:200]
    if len(diff_text) > 200:
        summary += "..."
    return summary, diff_text


def record_version(document: DocumentState, editor: User, previous: str, updated: str) -> None:
    summary, diff_text = build_diff_summary(previous, updated)
    version = DocumentVersion(
        document_id=document.id,
        editor_id=editor.id,
        summary=summary,
        diff=diff_text,
        content=updated,
    )
    db.session.add(version)
    db.session.commit()

    # enforce only last 10 versions retained
    ids_to_keep = (
        select(DocumentVersion.id)
        .where(DocumentVersion.document_id == document.id)
        .order_by(DocumentVersion.timestamp.desc())
        .limit(10)
    )
    DocumentVersion.query.filter(
        DocumentVersion.document_id == document.id,
        ~DocumentVersion.id.in_(ids_to_keep),
    ).delete(synchronize_session=False)
    db.session.commit()


def broadcast_history(document_id: int) -> None:
    document = db.session.get(DocumentState, document_id)
    if not document:
        return
    versions = (
        DocumentVersion.query.filter_by(document_id=document.id)
        .order_by(DocumentVersion.timestamp.desc())
        .limit(10)
        .all()
    )
    payload = [
        {
            "id": version.id,
            "timestamp": version.timestamp.isoformat(),
            "editor": version.editor.username,
            "summary": version.summary,
            "diff": version.diff,
        }
        for version in versions
    ]
    socketio.emit("version_history", payload, to="document")


def ranges_overlap(range_a: tuple[int, int], range_b: tuple[int, int]) -> bool:
    start_a, end_a = range_a
    start_b, end_b = range_b
    return max(start_a, start_b) < min(end_a, end_b)


def get_conflict_payload(new_range: tuple[int, int], editor_username: str) -> dict | None:
    cutoff = datetime.utcnow() - timedelta(seconds=1)
    conflicts = []
    for update in list(recent_updates):
        if update["timestamp"] < cutoff:
            continue
        if update["username"] == editor_username:
            continue
        if ranges_overlap(update["range"], new_range):
            conflicts.append(update)
    if not conflicts:
        return None

    conflict_users = sorted({upd["username"] for upd in conflicts} | {editor_username})
    min_index = min([upd["range"][0] for upd in conflicts] + [new_range[0]])
    max_index = max([upd["range"][1] for upd in conflicts] + [new_range[1]])
    return {
        "range": [min_index, max_index],
        "users": conflict_users,
        "timestamp": datetime.utcnow().isoformat(),
    }


@socketio.on("join_document")
def handle_join_document(data):
    if not current_user.is_authenticated:
        emit("auth_error", {"message": "Authentication required"})
        return
    document = ensure_document()
    join_room("document")
    with presence_lock:
        online_users[request.sid] = current_user.username
        emit(
            "presence",
            {"count": len(set(online_users.values()))},
            to="document",
        )
    emit(
        "document_state",
        {
            "content": document.content,
            "version": document.version,
            "updated_at": document.updated_at.isoformat(),
        },
    )
    broadcast_history(document.id)


@socketio.on("disconnect")
def handle_disconnect():
    with presence_lock:
        if request.sid in online_users:
            del online_users[request.sid]
            emit(
                "presence",
                {"count": len(set(online_users.values()))},
                to="document",
            )
    leave_room("document")


@socketio.on("edit_document")
def handle_edit_document(data):
    if not current_user.is_authenticated:
        emit("auth_error", {"message": "Authentication required"})
        return
    content = data.get("content", "")
    try:
        selection_start = int(data.get("cursorStart", 0))
        selection_end = int(data.get("cursorEnd", selection_start))
    except (TypeError, ValueError):
        selection_start = 0
        selection_end = 0

    if selection_end < selection_start:
        selection_start, selection_end = selection_end, selection_start

    with doc_lock:
        document = ensure_document()
        previous_content = document.content
        now = datetime.utcnow()
        document.content = content
        document.updated_at = now
        document.version += 1
        db.session.commit()
        record_version(document, current_user, previous_content, content)

    conflict_payload = get_conflict_payload((selection_start, selection_end), current_user.username)
    recent_updates.append(
        {
            "timestamp": datetime.utcnow(),
            "range": (selection_start, selection_end if selection_end > selection_start else selection_start + 1),
            "username": current_user.username,
        }
    )

    socketio.emit(
        "document_state",
        {
            "content": content,
            "version": document.version,
            "updated_at": document.updated_at.isoformat(),
            "editor": current_user.username,
        },
        to="document",
    )
    broadcast_history(document.id)
    if conflict_payload:
        socketio.emit("conflict", conflict_payload, to="document")


@app.route("/health")
def health():
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}


with app.app_context():
    init_db()


if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
