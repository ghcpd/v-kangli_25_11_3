from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_socketio import SocketIO, emit, join_room, leave_room
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import json
import uuid

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here-change-in-production'
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# In-memory storage (replace with database in production)
users_db = {}
documents = {
    'default': {
        'content': '',
        'last_modified': datetime.now().isoformat(),
        'last_editor': None
    }
}
document_versions = {
    'default': []
}
online_users = {}
active_edits = {}  # Track active editing regions for conflict detection

class User(UserMixin):
    def __init__(self, user_id, username):
        self.id = user_id
        self.username = username

@login_manager.user_loader
def load_user(user_id):
    if user_id in users_db:
        return User(user_id, users_db[user_id]['username'])
    return None

@app.route('/')
def index():
    if current_user.is_authenticated:
        return render_template('index.html', username=current_user.username)
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        # Find user by username
        user_id = None
        for uid, user_data in users_db.items():
            if user_data['username'] == username:
                user_id = uid
                break
        
        if user_id and check_password_hash(users_db[user_id]['password'], password):
            user = User(user_id, username)
            login_user(user)
            return jsonify({'success': True, 'message': 'Login successful'})
        
        return jsonify({'success': False, 'message': 'Invalid username or password'}), 401
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        # Check if username already exists
        for user_data in users_db.values():
            if user_data['username'] == username:
                return jsonify({'success': False, 'message': 'Username already exists'}), 400
        
        # Create new user
        user_id = str(uuid.uuid4())
        users_db[user_id] = {
            'username': username,
            'password': generate_password_hash(password)
        }
        
        return jsonify({'success': True, 'message': 'Registration successful'})
    
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/api/document/<doc_id>')
@login_required
def get_document(doc_id):
    if doc_id not in documents:
        documents[doc_id] = {
            'content': '',
            'last_modified': datetime.now().isoformat(),
            'last_editor': None
        }
        document_versions[doc_id] = []
    
    return jsonify(documents[doc_id])

@app.route('/api/document/<doc_id>/versions')
@login_required
def get_versions(doc_id):
    if doc_id not in document_versions:
        document_versions[doc_id] = []
    
    return jsonify(document_versions[doc_id])

@socketio.on('connect')
def handle_connect():
    if current_user.is_authenticated:
        user_id = current_user.id
        username = current_user.username
        
        online_users[request.sid] = {
            'user_id': user_id,
            'username': username
        }
        
        join_room('default')
        
        # Broadcast updated user count
        emit('user_count', {'count': len(online_users)}, broadcast=True)
        
        # Send current document state
        emit('document_update', documents['default'])
        
        print(f"User {username} connected. Total online: {len(online_users)}")

@socketio.on('disconnect')
def handle_disconnect():
    if request.sid in online_users:
        username = online_users[request.sid]['username']
        del online_users[request.sid]
        
        # Clear any active edits from this user
        keys_to_remove = [key for key, value in active_edits.items() if value['sid'] == request.sid]
        for key in keys_to_remove:
            del active_edits[key]
        
        # Broadcast updated user count
        emit('user_count', {'count': len(online_users)}, broadcast=True)
        
        print(f"User {username} disconnected. Total online: {len(online_users)}")

@socketio.on('document_change')
def handle_document_change(data):
    if not current_user.is_authenticated:
        return
    
    doc_id = data.get('doc_id', 'default')
    content = data.get('content', '')
    cursor_position = data.get('cursor_position', 0)
    
    # Calculate the edit range (simplified)
    edit_start = max(0, cursor_position - 50)
    edit_end = min(len(content), cursor_position + 50)
    edit_region = f"{edit_start}-{edit_end}"
    
    # Conflict detection: check if another user is editing nearby
    conflicts = []
    for region, edit_info in list(active_edits.items()):
        if region != edit_region and edit_info['sid'] != request.sid:
            # Check for overlap
            other_start, other_end = map(int, region.split('-'))
            if not (edit_end < other_start or edit_start > other_end):
                conflicts.append({
                    'user': edit_info['username'],
                    'region': region,
                    'timestamp': edit_info['timestamp']
                })
    
    # Update active edits
    active_edits[edit_region] = {
        'sid': request.sid,
        'username': online_users[request.sid]['username'],
        'timestamp': datetime.now().isoformat()
    }
    
    # Last Write Wins strategy
    old_content = documents[doc_id]['content']
    timestamp = datetime.now().isoformat()
    
    documents[doc_id] = {
        'content': content,
        'last_modified': timestamp,
        'last_editor': current_user.username
    }
    
    # Calculate diff summary
    diff_summary = calculate_diff_summary(old_content, content)
    
    # Add to version history (keep last 10)
    version_entry = {
        'editor_id': current_user.id,
        'editor_name': current_user.username,
        'timestamp': timestamp,
        'diff_summary': diff_summary,
        'content_length': len(content)
    }
    
    if doc_id not in document_versions:
        document_versions[doc_id] = []
    
    document_versions[doc_id].append(version_entry)
    
    # Keep only last 10 versions
    if len(document_versions[doc_id]) > 10:
        document_versions[doc_id] = document_versions[doc_id][-10:]
    
    # Broadcast to all clients except sender
    emit('document_update', {
        'content': content,
        'last_modified': timestamp,
        'last_editor': current_user.username,
        'conflicts': conflicts
    }, broadcast=True, include_self=False)
    
    # If there are conflicts, notify the sender
    if conflicts:
        emit('conflict_detected', {
            'conflicts': conflicts,
            'region': edit_region
        })
        print(f"Conflict detected: {current_user.username} editing region {edit_region}")

@socketio.on('cursor_move')
def handle_cursor_move(data):
    """Track cursor movements to clear stale edit regions"""
    cursor_position = data.get('cursor_position', 0)
    
    # Remove stale edits from this user
    keys_to_remove = []
    for region, edit_info in active_edits.items():
        if edit_info['sid'] == request.sid:
            # Check if cursor moved away from this region
            start, end = map(int, region.split('-'))
            if cursor_position < start - 100 or cursor_position > end + 100:
                keys_to_remove.append(region)
    
    for key in keys_to_remove:
        del active_edits[key]

def calculate_diff_summary(old_content, new_content):
    """Calculate a simple diff summary"""
    old_len = len(old_content)
    new_len = len(new_content)
    diff = new_len - old_len
    
    if diff > 0:
        return f"Added {diff} characters"
    elif diff < 0:
        return f"Removed {abs(diff)} characters"
    else:
        return "Modified content (same length)"

if __name__ == '__main__':
    print("=" * 60)
    print("CollabDocs Server Starting")
    print("=" * 60)
    print("Access the application at: http://localhost:5000")
    print("=" * 60)
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)
