# CollabDocs Prototype

CollabDocs is a Flask + Flask-SocketIO prototype that demonstrates real-time collaborative text editing with basic authentication, conflict visualization, and change history tracking.

## Getting Started

1. Create and activate a virtual environment (optional but recommended).
2. Install dependencies:
	```bash
	pip install -r requirements.txt
	```
3. Run the development server:
	```bash
	python app.py
	```
4. Open `http://localhost:5000` in multiple browser windows to observe live collaboration.

## Features

- User registration and login backed by SQLite with password hashing.
- Real-time document synchronization using Socket.IO with a 400 ms client-side debounce.
- Last-writer-wins merging with conflict highlighting when overlapping edits occur within a short window.
- Presence indicator that tracks connected collaborators.
- Version history retaining the 10 most recent edits, including editor, timestamp, and diff summary.
- Conflict log accessible via `GET /api/conflicts` for debugging or audits.

## Testing

Run the automated test suite with:

```bash
pytest
```

The suite exercises authentication, version history tracking, and conflict logging behaviors. A helper script `run_test.sh` is included for one-click installation and test execution on Unix-like shells.