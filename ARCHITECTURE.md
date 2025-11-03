# CollabDocs - System Architecture

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                          CollabDocs System                          │
└─────────────────────────────────────────────────────────────────────┘

┌───────────────┐         ┌───────────────┐         ┌───────────────┐
│   Browser 1   │         │   Browser 2   │         │   Browser N   │
│               │         │               │         │               │
│  ┌─────────┐  │         │  ┌─────────┐  │         │  ┌─────────┐  │
│  │ User A  │  │         │  │ User B  │  │         │  │ User N  │  │
│  └─────────┘  │         │  └─────────┘  │         │  └─────────┘  │
│               │         │               │         │               │
│  index.html   │         │  index.html   │         │  index.html   │
│  client.js    │         │  client.js    │         │  client.js    │
└───────┬───────┘         └───────┬───────┘         └───────┬───────┘
        │                         │                         │
        │  Socket.IO (WebSocket)  │                         │
        └─────────────────────────┼─────────────────────────┘
                                  │
                      ┌───────────▼───────────┐
                      │                       │
                      │   Flask Server        │
                      │   (app.py)            │
                      │                       │
                      │   Port: 5000          │
                      └───────────┬───────────┘
                                  │
                ┌─────────────────┼─────────────────┐
                │                 │                 │
        ┌───────▼───────┐ ┌──────▼──────┐ ┌───────▼────────┐
        │               │ │             │ │                │
        │  Flask-Login  │ │  SocketIO   │ │  Data Storage  │
        │               │ │             │ │                │
        │  - Sessions   │ │  - Events   │ │  - users_db    │
        │  - Auth       │ │  - Rooms    │ │  - documents   │
        │               │ │  - Emit     │ │  - versions    │
        └───────────────┘ └─────────────┘ └────────────────┘
```

---

## Component Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         Frontend (Client)                           │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │  Templates (HTML + CSS)                                      │  │
│  ├──────────────────────────────────────────────────────────────┤  │
│  │  • login.html       - User login interface                   │  │
│  │  • register.html    - User registration form                 │  │
│  │  • index.html       - Main collaborative editor              │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                     │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │  Client-Side Logic (JavaScript)                              │  │
│  ├──────────────────────────────────────────────────────────────┤  │
│  │  client.js                                                    │  │
│  │  ┌─────────────────────────────────────────────────────────┐ │  │
│  │  │ • Socket.IO Client                                      │ │  │
│  │  │ • Debounce Logic (400ms)                                │ │  │
│  │  │ • Document Synchronization                              │ │  │
│  │  │ • Conflict Detection                                    │ │  │
│  │  │ • UI Updates                                            │ │  │
│  │  │ • Event Handlers                                        │ │  │
│  │  └─────────────────────────────────────────────────────────┘ │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘

                                  ▲ │
                                  │ │ WebSocket / HTTP
                                  │ ▼

┌─────────────────────────────────────────────────────────────────────┐
│                         Backend (Server)                            │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │  Flask Application (app.py)                                  │  │
│  ├──────────────────────────────────────────────────────────────┤  │
│  │                                                              │  │
│  │  HTTP Routes                                                 │  │
│  │  ┌────────────────────────────────────────────────────────┐ │  │
│  │  │ GET  /                    - Main editor (auth required) │ │  │
│  │  │ GET  /login               - Login page                  │ │  │
│  │  │ POST /login               - Authenticate user           │ │  │
│  │  │ GET  /register            - Registration page           │ │  │
│  │  │ POST /register            - Create new user             │ │  │
│  │  │ GET  /logout              - Logout user                 │ │  │
│  │  │ GET  /api/document/<id>   - Get document                │ │  │
│  │  │ GET  /api/document/<id>/versions - Get history          │ │  │
│  │  └────────────────────────────────────────────────────────┘ │  │
│  │                                                              │  │
│  │  SocketIO Events                                             │  │
│  │  ┌────────────────────────────────────────────────────────┐ │  │
│  │  │ connect           - User connects                       │ │  │
│  │  │ disconnect        - User disconnects                    │ │  │
│  │  │ document_change   - Document updated (receive)          │ │  │
│  │  │ document_update   - Broadcast changes (send)            │ │  │
│  │  │ cursor_move       - Track cursor position               │ │  │
│  │  │ user_count        - Broadcast online count              │ │  │
│  │  │ conflict_detected - Notify of conflicts                 │ │  │
│  │  └────────────────────────────────────────────────────────┘ │  │
│  │                                                              │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                     │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │  Authentication Layer (Flask-Login)                          │  │
│  ├──────────────────────────────────────────────────────────────┤  │
│  │  • User class (UserMixin)                                    │  │
│  │  • Login manager                                             │  │
│  │  • Session management                                        │  │
│  │  • Password hashing (Werkzeug)                               │  │
│  │  • @login_required decorator                                 │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                     │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │  Data Storage (In-Memory)                                    │  │
│  ├──────────────────────────────────────────────────────────────┤  │
│  │  users_db = {                                                │  │
│  │    user_id: {                                                │  │
│  │      username: str,                                          │  │
│  │      password: str (hashed)                                  │  │
│  │    }                                                         │  │
│  │  }                                                           │  │
│  │                                                              │  │
│  │  documents = {                                               │  │
│  │    doc_id: {                                                 │  │
│  │      content: str,                                           │  │
│  │      last_modified: str (ISO timestamp),                     │  │
│  │      last_editor: str                                        │  │
│  │    }                                                         │  │
│  │  }                                                           │  │
│  │                                                              │  │
│  │  document_versions = {                                       │  │
│  │    doc_id: [                                                 │  │
│  │      {                                                       │  │
│  │        editor_id: str,                                       │  │
│  │        editor_name: str,                                     │  │
│  │        timestamp: str,                                       │  │
│  │        diff_summary: str,                                    │  │
│  │        content_length: int                                   │  │
│  │      }                                                       │  │
│  │    ]  # Max 10 versions                                     │  │
│  │  }                                                           │  │
│  │                                                              │  │
│  │  online_users = {                                            │  │
│  │    socket_id: {                                              │  │
│  │      user_id: str,                                           │  │
│  │      username: str                                           │  │
│  │    }                                                         │  │
│  │  }                                                           │  │
│  │                                                              │  │
│  │  active_edits = {                                            │  │
│  │    region: {                                                 │  │
│  │      sid: str,                                               │  │
│  │      username: str,                                          │  │
│  │      timestamp: str                                          │  │
│  │    }                                                         │  │
│  │  }                                                           │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Data Flow Diagrams

### 1. User Registration Flow

```
┌──────────┐                                              ┌──────────┐
│ Browser  │                                              │  Server  │
└────┬─────┘                                              └────┬─────┘
     │                                                         │
     │  1. Fill registration form                             │
     │     (username, password)                               │
     │                                                         │
     │  2. POST /register                                     │
     ├────────────────────────────────────────────────────────>│
     │     { username, password }                             │
     │                                                         │
     │                                      3. Check if       │
     │                                         username exists│
     │                                                   ┌─────┤
     │                                                   │     │
     │                                                   └────>│
     │                                                         │
     │                                      4. Hash password   │
     │                                                   ┌─────┤
     │                                                   │     │
     │                                                   └────>│
     │                                                         │
     │                                      5. Store user in  │
     │                                         users_db        │
     │                                                   ┌─────┤
     │                                                   │     │
     │                                                   └────>│
     │                                                         │
     │  6. Response { success: true }                         │
     │<────────────────────────────────────────────────────────┤
     │                                                         │
     │  7. Redirect to /login                                 │
     │                                                         │
     ▼                                                         ▼
```

### 2. User Login Flow

```
┌──────────┐                                              ┌──────────┐
│ Browser  │                                              │  Server  │
└────┬─────┘                                              └────┬─────┘
     │                                                         │
     │  1. Fill login form                                    │
     │     (username, password)                               │
     │                                                         │
     │  2. POST /login                                        │
     ├────────────────────────────────────────────────────────>│
     │     { username, password }                             │
     │                                                         │
     │                                      3. Find user by   │
     │                                         username        │
     │                                                   ┌─────┤
     │                                                   │     │
     │                                                   └────>│
     │                                                         │
     │                                      4. Verify password│
     │                                         hash            │
     │                                                   ┌─────┤
     │                                                   │     │
     │                                                   └────>│
     │                                                         │
     │                                      5. Create session │
     │                                         (Flask-Login)   │
     │                                                   ┌─────┤
     │                                                   │     │
     │                                                   └────>│
     │                                                         │
     │  6. Response { success: true }                         │
     │<────────────────────────────────────────────────────────┤
     │     + Set-Cookie: session=...                          │
     │                                                         │
     │  7. Redirect to /                                      │
     │                                                         │
     ▼                                                         ▼
```

### 3. Real-time Document Editing Flow

```
┌──────────┐     ┌──────────┐     ┌──────────┐     ┌──────────┐
│ User A   │     │ User B   │     │  Server  │     │ User C   │
└────┬─────┘     └────┬─────┘     └────┬─────┘     └────┬─────┘
     │                │                │                │
     │ 1. Type text   │                │                │
     ├──────┐         │                │                │
     │      │ Debounce│                │                │
     │<─────┘ 400ms   │                │                │
     │                │                │                │
     │ 2. Emit        │                │                │
     │  document_change                │                │
     ├────────────────┼───────────────>│                │
     │   { content, cursor_pos }       │                │
     │                │                │                │
     │                │    3. Update   │                │
     │                │       documents│                │
     │                │          ┌─────┤                │
     │                │          │     │                │
     │                │          └────>│                │
     │                │                │                │
     │                │    4. Add to   │                │
     │                │       versions │                │
     │                │          ┌─────┤                │
     │                │          │     │                │
     │                │          └────>│                │
     │                │                │                │
     │                │    5. Check    │                │
     │                │       conflicts│                │
     │                │          ┌─────┤                │
     │                │          │     │                │
     │                │          └────>│                │
     │                │                │                │
     │                │    6. Broadcast│                │
     │                │      document_ │                │
     │                │         update │                │
     │                │<───────────────┤──────────────> │
     │                │                │                │
     │                │ 7. Update UI   │    7. Update UI│
     │                ├──────┐         │          ┌─────┤
     │                │      │         │          │     │
     │                │<─────┘         │          └────>│
     │                │                │                │
     ▼                ▼                ▼                ▼
```

### 4. Conflict Detection Flow

```
┌──────────┐     ┌──────────┐                 ┌──────────┐
│ User A   │     │  Server  │                 │ User B   │
└────┬─────┘     └────┬─────┘                 └────┬─────┘
     │                │                            │
     │ 1. Edit        │                            │
     │  region        │               1. Edit      │
     │  100-150       │                  region    │
     ├───────────────>│<───────────────┤ 120-170  │
     │                │                            │
     │    2. Detect   │                            │
     │       overlap  │                            │
     │          ┌─────┤                            │
     │          │     │ Regions overlap!           │
     │          │     │ 100-150 ∩ 120-170 ≠ ∅     │
     │          └────>│                            │
     │                │                            │
     │    3. Emit     │         3. Emit            │
     │  conflict_     │           conflict_        │
     │   detected     │            detected        │
     │<───────────────┤───────────────────────────>│
     │                │                            │
     │ 4. Show warning│         4. Show warning    │
     ├──────┐         │                      ┌─────┤
     │      │ Yellow  │                      │Red  │
     │      │ banner  │                      │border
     │<─────┘         │                      └────>│
     │                │                            │
     │ 5. Last Write  │                            │
     │    Wins (LWW)  │                            │
     │          ┌─────┤                            │
     │          │Most │                            │
     │          │recent                            │
     │          │wins │                            │
     │          └────>│                            │
     │                │                            │
     ▼                ▼                            ▼
```

---

## Sequence Diagrams

### Complete Collaboration Session

```
Time
 │
 │  User A Joins
 ├──────────────────────────────────────────────
 │  • Connects to server
 │  • Authenticates
 │  • Joins room "default"
 │  • Receives current document
 │  • User count: 1
 │
 │  User B Joins
 ├──────────────────────────────────────────────
 │  • Connects to server
 │  • Authenticates
 │  • Joins room "default"
 │  • Receives current document
 │  • User count: 2 (broadcast to all)
 │
 │  Collaborative Editing
 ├──────────────────────────────────────────────
 │  User A types:
 │    ├─> Debounce 400ms
 │    ├─> Send to server
 │    ├─> Server updates document
 │    ├─> Server broadcasts to User B
 │    └─> User B sees changes
 │
 │  User B types (different location):
 │    ├─> Debounce 400ms
 │    ├─> Send to server
 │    ├─> Server updates document
 │    ├─> Server broadcasts to User A
 │    └─> User A sees changes
 │
 │  Conflict Scenario
 ├──────────────────────────────────────────────
 │  User A & B type simultaneously (same region):
 │    ├─> Both send after debounce
 │    ├─> Server detects overlap
 │    ├─> Server applies Last Write Wins
 │    ├─> Server notifies both of conflict
 │    ├─> Visual indicators shown
 │    └─> Conflict clears after 5s
 │
 │  Version History
 ├──────────────────────────────────────────────
 │  Each edit:
 │    ├─> Creates version entry
 │    ├─> Stores: editor, time, diff
 │    ├─> Keeps last 10 versions
 │    └─> Broadcasts to all clients
 │
 │  User A Leaves
 ├──────────────────────────────────────────────
 │  • Disconnects from server
 │  • Server removes from online_users
 │  • Server broadcasts user count: 1
 │  • User B sees updated count
 │
 │  User B Leaves
 ├──────────────────────────────────────────────
 │  • Disconnects from server
 │  • Server removes from online_users
 │  • User count: 0
 │
 ▼
```

---

## Technology Stack

```
┌─────────────────────────────────────────────────────────────┐
│                      Technology Stack                       │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Frontend                                                   │
│  ┌───────────────────────────────────────────────────────┐ │
│  │  • HTML5                                              │ │
│  │  • CSS3 (Gradients, Flexbox, Animations)             │ │
│  │  • JavaScript ES6+                                    │ │
│  │  • Socket.IO Client 4.5.4                            │ │
│  └───────────────────────────────────────────────────────┘ │
│                                                             │
│  Backend                                                    │
│  ┌───────────────────────────────────────────────────────┐ │
│  │  • Python 3.7+                                        │ │
│  │  • Flask 3.0.0                                        │ │
│  │  • Flask-SocketIO 5.3.5                              │ │
│  │  • Flask-Login 0.6.3                                 │ │
│  │  • Werkzeug 3.0.1 (password hashing)                 │ │
│  │  • eventlet 0.33.3 (async I/O)                       │ │
│  └───────────────────────────────────────────────────────┘ │
│                                                             │
│  Communication                                              │
│  ┌───────────────────────────────────────────────────────┐ │
│  │  • WebSocket (Socket.IO)                             │ │
│  │  • HTTP/HTTPS                                        │ │
│  │  • JSON data format                                  │ │
│  └───────────────────────────────────────────────────────┘ │
│                                                             │
│  Development & Testing                                      │
│  ┌───────────────────────────────────────────────────────┐ │
│  │  • unittest (Python testing)                         │ │
│  │  • Bash/Batch scripts                                │ │
│  │  • Git version control                               │ │
│  └───────────────────────────────────────────────────────┘ │
│                                                             │
│  Deployment                                                 │
│  ┌───────────────────────────────────────────────────────┐ │
│  │  • Docker                                            │ │
│  │  • docker-compose                                    │ │
│  └───────────────────────────────────────────────────────┘ │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## Deployment Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Production Deployment                     │
└─────────────────────────────────────────────────────────────┘

                    ┌──────────────────┐
                    │                  │
                    │  Load Balancer   │
                    │  (Nginx/HAProxy) │
                    │                  │
                    └────────┬─────────┘
                             │
            ┌────────────────┼────────────────┐
            │                │                │
    ┌───────▼──────┐ ┌──────▼─────┐ ┌───────▼──────┐
    │              │ │            │ │              │
    │  CollabDocs  │ │ CollabDocs │ │  CollabDocs  │
    │  Instance 1  │ │ Instance 2 │ │  Instance N  │
    │              │ │            │ │              │
    │  Container   │ │ Container  │ │  Container   │
    └──────┬───────┘ └─────┬──────┘ └──────┬───────┘
           │               │               │
           └───────────────┼───────────────┘
                           │
                  ┌────────▼────────┐
                  │                 │
                  │  Redis/MongoDB  │
                  │  (Session Store)│
                  │                 │
                  └─────────────────┘

Note: Current implementation uses in-memory storage.
For production, replace with persistent database.
```

---

## File Structure

```
v-kangli_25_11_3/
│
├── app.py                  # Main Flask application
├── requirements.txt        # Python dependencies
├── .gitignore             # Git ignore rules
│
├── templates/             # HTML templates
│   ├── login.html         # Login page
│   ├── register.html      # Registration page
│   └── index.html         # Main editor
│
├── static/                # Static assets
│   └── client.js          # Client-side JavaScript
│
├── setup.sh               # Linux/Mac setup script
├── setup.bat              # Windows setup script
│
├── run_test.sh            # Linux/Mac test runner
├── run_test.bat           # Windows test runner
│
├── test_app.py            # Unit tests
├── demo.py                # Demo script
├── quickstart.py          # One-command setup
│
├── Dockerfile             # Docker configuration
├── docker-compose.yml     # Docker Compose config
│
├── README.md              # Main documentation
├── FEATURE_GUIDE.md       # Feature demonstrations
├── PROJECT_SUMMARY.md     # Project overview
└── ARCHITECTURE.md        # This file
```

---

**CollabDocs System Architecture Documentation**

*For implementation details, see source code comments.*
*For usage instructions, see README.md and FEATURE_GUIDE.md.*
