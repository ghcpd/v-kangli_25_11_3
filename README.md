# CollabDocs Prototype

CollabDocs is a Flask + Flask-SocketIO prototype for real-time collaborative text editing with last-write-wins conflict resolution, presence tracking, and version history.

## 🚀 Quick Start

```bash
pip install -r requirements.txt
python app.py
```

Open your browser at <http://localhost:5000>, register a user, log in, and start editing. Open the page in multiple tabs to simulate multiple collaborators.

## 🧪 Testing

```bash
bash run_test.sh
```

or directly:

```bash
python -m pytest
```

Refer to `tests/TEST_REPORT_TEMPLATE.md` for documenting manual or automated test runs.

## 📁 Project Layout

- `app.py` – Flask application, authentication, Socket.IO event handling, and history persistence.
- `templates/index.html` – UI for authentication, editing, presence, conflicts, and history.
- `static/client.js` – Client synchronization, debounce logic, conflict visualization, and history rendering.
- `tests/` – Automated tests and QA templates.
- `run_test.sh` – Convenience script for executing automated tests.