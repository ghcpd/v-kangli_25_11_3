import importlib
import os
import sys

import pytest


@pytest.fixture
def app_module(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    monkeypatch.setenv("COLLABDOCS_SECRET", "test-secret")

    if "app" in sys.modules:
        del sys.modules["app"]
    app_module = importlib.import_module("app")

    with app_module.app.app_context():
        app_module.db.drop_all()
        app_module.db.create_all()

    yield app_module

    # Clean up database session and in-memory trackers
    with app_module.app.app_context():
        app_module.db.session.remove()
    app_module.recent_updates.clear()
    app_module.online_users.clear()


@pytest.fixture
def app(app_module):
    return app_module.app


@pytest.fixture
def db(app_module):
    return app_module.db


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def socketio(app_module):
    return app_module.socketio


@pytest.fixture
def login_user(client):
    def _login(username: str = "alice", password: str = "password"):  # noqa: B008
        client.post(
            "/register",
            data={"username": username, "password": password},
            follow_redirects=True,
        )
        return username, password

    return _login
