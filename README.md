# CollabDocs Prototype

Real-time collaborative document editing web application built with Flask + Flask-SocketIO.

## Features
- Multi-user real-time text editing (Last Write Wins strategy)
- User registration & login (in-memory, prototype)
- Online presence count broadcast
- Debounced client edits (400ms) to reduce network chatter
- Version history (last 10 edits) with diff summary and timestamps
- Simple conflict detection heuristic (overlapping recent edit ranges) with visualization

## Getting Started

### Prerequisites
- Python 3.11+
- Node not required (pure Python + vanilla JS client)

### Install & Run
```powershell
python -m venv .venv; .\.venv\Scripts\activate
python -m pip install -r requirements.txt
python app.py
```
Then open http://localhost:5000 in multiple browser windows.

### Docker
```powershell
docker build -t collabdocs .
docker run -p 5000:5000 collabdocs
```

## Testing
Run automated tests (prototype coverage):
```powershell
bash run_test.sh
```
Windows (Git Bash) or adjust manually:
```powershell
python -m pip install -r requirements.txt
pytest -q
```
Test report template: `TEST_REPORT_TEMPLATE.md`

## File Overview
- `app.py` - Flask app, Socket.IO events, auth, version history, conflict detection
- `templates/index.html` - UI for login & editor + history
- `static/client.js` - Client-side realtime logic & debouncing
- `requirements.txt` - Dependencies
- `test_app.py` - Basic pytest-based tests
- `run_test.sh` - Convenience script for test execution
- `Dockerfile` - Container build
- `TEST_REPORT_TEMPLATE.md` - Markdown template for documenting test runs

## Limitations / Next Steps
- In-memory storage only (users, document, versions)
- Conflict detection is heuristic; future improvement: Operational Transform or CRDT
- No per-user cursor broadcasting
- Diff summary truncated and simplistic
- Tests don't fully simulate multi-user sockets concurrently (session handling complexity)

## Security Notes
- Prototype only; do not use in production without persistent storage, proper password policies, CSRF protection, and HTTPS.

## License
Open-source prototype (add specific license here).
