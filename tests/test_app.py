import pytest

from app import create_app, reset_state, socketio


@pytest.fixture()
def app(tmp_path, monkeypatch):
    db_path = tmp_path / "test_collabdocs.db"
    monkeypatch.setenv("COLLABDOCS_DB", str(db_path))
    test_app = create_app({"TESTING": True, "WTF_CSRF_ENABLED": False})
    with test_app.app_context():
        reset_state()
    yield test_app
    with test_app.app_context():
        reset_state()


@pytest.fixture()
def client(app):
    return app.test_client()


def register(client, username, password):
    return client.post(
        "/register",
        data={"username": username, "password": password},
        follow_redirects=True,
    )


def login(client, username, password):
    return client.post(
        "/login",
        data={"username": username, "password": password},
        follow_redirects=True,
    )


def test_register_and_login_flow(client):
    response = register(client, "alice", "secret")
    assert b"Registration successful" in response.data

    response = login(client, "alice", "secret")
    assert b"Logged in successfully" in response.data


def test_version_history_and_api(client, app):
    register(client, "alice", "secret")
    login(client, "alice", "secret")

    sio_client = socketio.test_client(app, flask_test_client=client)
    assert sio_client.is_connected()

    sio_client.emit(
        "client_update",
        {"content": "Hello", "cursorStart": 0, "cursorEnd": 5},
        namespace="/",
    )
    socketio.sleep(0)

    api_response = client.get("/api/versions")
    assert api_response.status_code == 200
    data = api_response.get_json()
    assert isinstance(data, list)
    assert data
    assert data[-1]["editor"] == "alice"
    assert data[-1]["summary"]

    sio_client.disconnect()


def test_conflict_detection(client, app):
    register(client, "alice", "secret")
    register(client, "bob", "hunter2")

    login(client, "alice", "secret")
    alice_socket = socketio.test_client(app, flask_test_client=client)
    assert alice_socket.is_connected()
    alice_socket.get_received()

    bob_client = app.test_client()
    login(bob_client, "bob", "hunter2")
    bob_socket = socketio.test_client(app, flask_test_client=bob_client)
    assert bob_socket.is_connected()
    bob_socket.get_received()

    alice_socket.emit(
        "client_update",
        {"content": "Alpha", "cursorStart": 0, "cursorEnd": 5},
        namespace="/",
    )
    socketio.sleep(0)

    bob_socket.emit(
        "client_update",
        {"content": "Beta", "cursorStart": 0, "cursorEnd": 4},
        namespace="/",
    )
    socketio.sleep(0)
    resp = client.get("/api/conflicts")
    assert resp.status_code == 200
    conflicts = resp.get_json()
    assert conflicts, "Conflicts API should record overlapping edits"
    assert {"alice", "bob"}.issubset(set(conflicts[-1]["users"]))
    assert conflicts[-1]["section"][0] <= conflicts[-1]["section"][1]

    alice_socket.disconnect()
    bob_socket.disconnect()
