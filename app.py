import os
import time
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, jsonify, make_response
from flask_socketio import SocketIO, emit, join_room, leave_room
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from difflib import unified_diff
from collections import deque

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key')

# In-memory stores (for prototype; replace with persistent DB for production)
USERS = {}
DOCUMENT = {
    'content': 'Welcome to CollabDocs!\nStart editing here...\n',
    'last_update_ts': time.time()
}
ONLINE_USERS = set()
VERSION_HISTORY = deque(maxlen=10)  # store last 10 versions
LAST_KNOWN_SEGMENTS = {}  # per-user last segment edited for conflict visualization

login_manager = LoginManager(app)
login_manager.login_view = 'index'

socketio = SocketIO(app, cors_allowed_origins="*")

class User(UserMixin):
    def __init__(self, id_, username, password_hash):
        self.id = id_
        self.username = username
        self.password_hash = password_hash

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

@login_manager.user_loader
def load_user(user_id):
    return USERS.get(user_id)

@app.route('/', methods=['GET'])
def index():
    if current_user.is_authenticated:
        return render_template('index.html', content=DOCUMENT['content'])
    return render_template('index.html', content=None)

@app.route('/register', methods=['POST'])
def register():
    username = request.form.get('username')
    password = request.form.get('password')
    if not username or not password:
        return redirect(url_for('index'))
    # ensure unique username
    if any(u.username == username for u in USERS.values()):
        return redirect(url_for('index'))
    user_id = str(len(USERS) + 1)
    user = User(user_id, username, generate_password_hash(password))
    USERS[user_id] = user
    login_user(user)
    return redirect(url_for('index'))

@app.route('/login', methods=['POST'])
def login():
    username = request.form.get('username')
    password = request.form.get('password')
    for user in USERS.values():
        if user.username == username and user.check_password(password):
            login_user(user)
            return redirect(url_for('index'))
    return redirect(url_for('index'))

@app.route('/logout')
@login_required
def logout():
    if current_user.is_authenticated:
        ONLINE_USERS.discard(current_user.id)
    logout_user()
    return redirect(url_for('index'))

@app.route('/history')
@login_required
def history():
    # Return JSON history
    return jsonify(list(VERSION_HISTORY))

@app.route('/presence')
@login_required
def presence():
    return jsonify({'online': len(ONLINE_USERS)})

@app.route('/document')
@login_required
def get_document():
    return jsonify({'content': DOCUMENT['content']})

# Socket.IO events
@socketio.on('connect')
def handle_connect():
    if current_user.is_authenticated:
        ONLINE_USERS.add(current_user.id)
        emit('presence_update', {'online': len(ONLINE_USERS)}, broadcast=True)
        emit('document_state', {'content': DOCUMENT['content']})

@socketio.on('disconnect')
def handle_disconnect():
    if current_user.is_authenticated:
        ONLINE_USERS.discard(current_user.id)
        emit('presence_update', {'online': len(ONLINE_USERS)}, broadcast=True)

@socketio.on('edit')
def handle_edit(data):
    """Handle an edit with Last Write Wins and simple conflict detection.
    data: {content: str, cursor_start: int, cursor_end: int}
    """
    # In normal operation require authentication; during TESTING allow to simplify unit tests.
    if not current_user.is_authenticated and not app.config.get('TESTING'):
        return

    new_content = data.get('content', '')
    cursor_start = data.get('cursor_start')
    cursor_end = data.get('cursor_end')

    old_content = DOCUMENT['content']

    # Conflict detection heuristic: overlapping segments edited within short time window by different users.
    segment = (cursor_start, cursor_end)
    conflicts = []
    now = time.time()
    user_id_current = current_user.id if getattr(current_user, 'is_authenticated', False) else 'anon'
    if getattr(current_user, 'is_authenticated', False):
        for user_id, (ts, seg) in list(LAST_KNOWN_SEGMENTS.items()):
            if user_id != user_id_current and ts > now - 2:  # within last 2 seconds
                # overlap condition
                if seg and segment and not (segment[1] <= seg[0] or segment[0] >= seg[1]):
                    conflicts.append({'user_id': user_id, 'segment': seg})
    LAST_KNOWN_SEGMENTS[user_id_current] = (now, segment)

    if new_content == old_content:
        return

    # Generate diff summary (first 200 chars of unified diff without line numbers verbosity)
    diff_lines = list(unified_diff(old_content.splitlines(), new_content.splitlines(), lineterm=''))
    summary = '\n'.join(diff_lines[:10])[:500]

    DOCUMENT['content'] = new_content
    DOCUMENT['last_update_ts'] = now
    version_entry = {
        'timestamp': datetime.utcnow().isoformat() + 'Z',
        'user': current_user.username if current_user.is_authenticated else 'test-user',
        'summary': summary,
        'length': len(new_content)
    }
    VERSION_HISTORY.appendleft(version_entry)

    emit('document_update', {
        'content': new_content,
        'timestamp': version_entry['timestamp'],
        'user': current_user.username if current_user.is_authenticated else 'test-user',
        'conflicts': conflicts
    }, broadcast=True)

if __name__ == '__main__':
    # Use eventlet for SocketIO async if available
    port = int(os.environ.get('PORT', 5000))
    socketio.run(app, host='0.0.0.0', port=port)
