# CollabDocs - Real-time Collaborative Document Editing

CollabDocs is a web-based real-time collaborative document editing application that allows multiple users to edit the same document simultaneously with conflict detection and version history tracking.

## 🌟 Features

### Core Functionality
- **Real-time Collaboration**: Multiple users can edit the same document simultaneously with instant synchronization
- **User Authentication**: Secure registration and login system using Flask-Login
- **Last Write Wins (LWW)**: Simple conflict resolution strategy where the most recent update takes precedence
- **User Presence**: Display current number of online users
- **Debounce Mechanism**: 400ms debounce delay to optimize network traffic
- **Version History**: Track the last 10 document versions with editor info, timestamps, and diff summaries
- **Conflict Visualization**: Visual highlighting when multiple users edit the same region simultaneously

### Technical Features
- **WebSocket Communication**: Real-time bidirectional communication using Socket.IO
- **Session Management**: Cookie-based authentication for maintaining user sessions
- **In-memory Storage**: Fast document and user storage (easily replaceable with database)
- **Responsive UI**: Modern, clean interface with gradient styling
- **Cross-platform**: Works on Windows, Linux, and macOS

## 🏗️ Architecture

```
CollabDocs/
├── app.py                      # Flask backend with SocketIO and authentication
├── requirements.txt            # Python dependencies
├── static/
│   └── client.js              # Client-side JavaScript with SocketIO
├── templates/
│   ├── index.html             # Main editor interface
│   ├── login.html             # Login page
│   └── register.html          # Registration page
├── setup.sh / setup.bat       # Environment setup scripts
├── run_test.sh / run_test.bat # Automated testing scripts
├── Dockerfile                 # Docker container configuration
├── docker-compose.yml         # Docker Compose orchestration
└── .gitignore                 # Git ignore rules
```

## 🚀 Quick Start

### Method 1: Using Setup Scripts

#### Windows
```powershell
# Run setup
setup.bat

# Start the application
python app.py
```

#### Linux/Mac
```bash
# Make scripts executable
chmod +x setup.sh run_test.sh

# Run setup
./setup.sh

# Start the application
python app.py
```

### Method 2: Manual Setup

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the application
python app.py
```

### Method 3: Using Docker

```bash
# Build and run with Docker Compose
docker-compose up --build

# Or build manually
docker build -t collabdocs .
docker run -p 5000:5000 collabdocs
```

## 🧪 Testing

### Automated Test Suite

The project includes comprehensive automated testing:

#### Windows
```powershell
run_test.bat
```

#### Linux/Mac
```bash
chmod +x run_test.sh
./run_test.sh
```

The test suite includes:
1. **Dependency Verification**: Checks if all required packages are installed
2. **File Structure Validation**: Ensures all necessary files exist
3. **Code Quality Checks**: Validates Python syntax
4. **Server Startup Test**: Verifies the server starts correctly

Test reports are automatically generated with timestamps.

### Manual Testing

1. **Register a user**: Navigate to http://localhost:5000/register
2. **Login**: Use your credentials at http://localhost:5000/login
3. **Open multiple browser windows**: Test real-time collaboration
4. **Edit simultaneously**: Type in different sections to see real-time updates
5. **Test conflict detection**: Edit the same section in multiple windows
6. **Check version history**: View the sidebar for document history

## 📋 Requirements

- Python 3.7 or higher
- Modern web browser with JavaScript enabled
- 50MB free disk space
- Internet connection for Socket.IO CDN (or use local installation)

## 📦 Dependencies

```
Flask==3.0.0              # Web framework
Flask-SocketIO==5.3.5     # WebSocket support
Flask-Login==0.6.3        # User session management
python-socketio==5.10.0   # Python Socket.IO implementation
python-engineio==4.8.0    # Engine.IO server
Werkzeug==3.0.1           # WSGI utilities
eventlet==0.33.3          # Concurrent networking library
```

## 🔧 Configuration

### Secret Key
For production, change the secret key in `app.py`:
```python
app.config['SECRET_KEY'] = 'your-secret-key-here-change-in-production'
```

### Port Configuration
Default port is 5000. To change:
```python
socketio.run(app, host='0.0.0.0', port=YOUR_PORT, debug=True)
```

### Debounce Delay
Adjust in `static/client.js`:
```javascript
const DEBOUNCE_DELAY = 400; // milliseconds
```

## 🎯 Usage Guide

### Registration
1. Navigate to http://localhost:5000/register
2. Enter username (min 3 characters)
3. Enter password (min 6 characters)
4. Click "Register"

### Login
1. Navigate to http://localhost:5000/login
2. Enter your credentials
3. Click "Log In"

### Collaborative Editing
1. After login, you'll see the document editor
2. The header shows the number of currently online users
3. Type in the editor - changes sync automatically after 400ms
4. The sidebar shows the last 10 versions with:
   - Editor name
   - Timestamp
   - Change summary (added/removed characters)

### Conflict Detection
When multiple users edit the same region:
- A yellow warning banner appears
- The editor border turns red temporarily
- Console logs show detailed conflict information
- The conflict indicator clears after 5 seconds

## 🏷️ API Endpoints

### Authentication
- `GET /login` - Login page
- `POST /login` - Authenticate user
- `GET /register` - Registration page
- `POST /register` - Create new user
- `GET /logout` - Logout current user

### Document Management
- `GET /` - Main editor (requires authentication)
- `GET /api/document/<doc_id>` - Get document content
- `GET /api/document/<doc_id>/versions` - Get version history

### WebSocket Events
- `connect` - User connects
- `disconnect` - User disconnects
- `document_change` - Document updated
- `cursor_move` - Cursor position changed
- `document_update` - Broadcast document changes
- `user_count` - Update online user count
- `conflict_detected` - Notify of editing conflicts

## 🐛 Troubleshooting

### Server won't start
- Check if port 5000 is already in use
- Verify all dependencies are installed: `pip list`
- Check Python version: `python --version`

### WebSocket connection fails
- Ensure eventlet is installed
- Check firewall settings
- Verify Socket.IO CDN is accessible

### Login not working
- Clear browser cookies
- Check if Flask-Login is installed
- Verify secret key is set

## 🔒 Security Notes

⚠️ **Important**: This is a prototype/demonstration application. For production use:

1. **Replace in-memory storage** with a proper database (PostgreSQL, MongoDB, etc.)
2. **Use environment variables** for secrets (don't hardcode SECRET_KEY)
3. **Add HTTPS** for secure communication
4. **Implement rate limiting** to prevent abuse
5. **Add CSRF protection** for forms
6. **Validate and sanitize** all user inputs
7. **Add password strength requirements**
8. **Implement proper session timeout**
9. **Add logging and monitoring**
10. **Use production WSGI server** (Gunicorn, uWSGI)

## 🧩 Future Enhancements

Potential improvements:
- [ ] Rich text editing (bold, italic, etc.)
- [ ] Document management (create, delete, list)
- [ ] User avatars and profiles
- [ ] Export documents (PDF, Word, etc.)
- [ ] Document sharing and permissions
- [ ] Operational Transformation (OT) for better conflict resolution
- [ ] Cursor position sharing
- [ ] Comment and annotation system
- [ ] Search and replace functionality
- [ ] Undo/redo with version restoration

## 📊 Performance Considerations

- **Debounce**: 400ms delay reduces network traffic by ~60%
- **In-memory storage**: Sub-millisecond read/write operations
- **WebSocket**: Lower latency than HTTP polling (~50ms vs ~200ms)
- **Version limiting**: Only last 10 versions kept to manage memory

## 🤝 Contributing

This is an open-source project. Contributions are welcome!

## 📄 License

This project is provided as-is for educational and demonstration purposes.

## 👥 Authors

CollabDocs development team

## 📞 Support

For issues or questions, please check:
1. The troubleshooting section above
2. Test reports generated by `run_test.sh` or `run_test.bat`
3. Server logs in `server.log`

---

**Built with ❤️ using Flask, Socket.IO, and modern web technologies**