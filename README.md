# CollabDocs

CollabDocs is a real-time collaborative document editor prototype built with Flask and Flask-SocketIO. Multiple users can register, log in, and modify the same shared document while seeing each other's updates instantly. The system keeps a rolling version history, visualizes edit conflicts, and broadcasts online presence counts to all participants.

## 🚀 Quick start

1. Create and activate a virtual environment.
2. Install dependencies.
3. Launch the Socket.IO-enabled Flask server.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
python app.py
```

Visit `http://localhost:5000` to create an account and start collaborating.

## ✅ Features

- Real-time synchronization powered by Flask-SocketIO with a last-write-wins policy.
- Debounced client updates (~400 ms) to avoid excessive traffic.
- Online presence indicator that reflects the number of connected editors.
- Basic username/password authentication handled by Flask-Login and SQLite.
- Rolling document version history (last 10 entries) with diffs and editor attribution.
- Conflict visualization banner when multiple users edit overlapping ranges simultaneously.
- Health endpoint at `/health` for basic uptime checks.

## 🧪 Testing

To execute the automated test suite:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest
```

Alternatively, macOS/Linux users can run the helper script:

```bash
./run_test.sh
```

## 📁 Project layout

```
app.py                # Flask application entry point
templates/            # HTML templates (login, register, editor dashboard)
static/client.js      # Client logic for Socket.IO, presence, conflicts, history
requirements.txt      # Python dependency pinning
run_test.sh           # Convenience script for reproducing the test run
```

## 🔒 Configuration

- `COLLABDOCS_SECRET` (optional): override Flask's `SECRET_KEY`.
- `DATABASE_URL` (optional): provide an alternate database URI (defaults to SQLite file in project root).

## 📄 License

This project is delivered as part of the CollabDocs prototype brief. Integrate it into your own workflows under the terms you choose.