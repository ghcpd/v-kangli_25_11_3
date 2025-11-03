import json
import time

import pytest

from app import CollaborationState, app as flask_app, init_db, socketio


@pytest.fixture(autouse=True)
def configure_app(tmp_path):
    db_path = tmp_path / "test.db"
    flask_app.config.update(
        TESTING=True,
        SECRET_KEY="test-secret",
        DATABASE=str(db_path),
    )
    flask_app.collaboration_state = CollaborationState()
    with flask_app.app_context():
        init_db(flask_app)
    yield


@pytest.fixture
def client():
    with flask_app.test_client() as client:
        yield client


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


def test_registration_and_login_flow(client):
    response = register(client, "alice", "password123")
    assert response.status_code == 200
    assert b"Registration successful" in response.data

    response = login(client, "alice", "password123")
    assert response.status_code == 200
    assert b"Logged in successfully" in response.data


def test_document_update_creates_history(client):
    register(client, "alice", "password123")
    login(client, "alice", "password123")

    sio_client = socketio.test_client(flask_app, flask_test_client=client)
    received = sio_client.get_received()
    assert any(event["name"] == "document_state" for event in received)

    timestamp = time.time()
    sio_client.emit(
        "document_update",
        {
            "content": "Hello world",
            "timestamp": timestamp,
            "selection": {"start": 0, "end": 5},
        },
    )
    socketio.sleep(0)

    updates = sio_client.get_received()
    assert any(event["name"] == "document_update" for event in updates)

    history_response = client.get("/history")
    assert history_response.status_code == 200
    payload = json.loads(history_response.data)
    versions = payload.get("versions", [])
    assert versions
    assert versions[0]["username"] == "alice"

    sio_client.disconnect()


def test_conflict_event_emitted():
    client_one = flask_app.test_client()
    register(client_one, "alice", "password123")
    login(client_one, "alice", "password123")
    sio_one = socketio.test_client(flask_app, flask_test_client=client_one)
    sio_one.get_received()

    client_two = flask_app.test_client()
    register(client_two, "bob", "password123")
    login(client_two, "bob", "password123")
    sio_two = socketio.test_client(flask_app, flask_test_client=client_two)
    sio_two.get_received()

    ts1 = time.time()
    sio_one.emit(
        "document_update",
        {
            "content": "abc",
            "timestamp": ts1,
            "selection": {"start": 0, "end": 3},
        },
    )
    socketio.sleep(0)
    sio_one.get_received()

    ts2 = ts1 + 0.1
    sio_two.emit(
        "document_update",
        {
            "content": "abcdef",
            "timestamp": ts2,
            "selection": {"start": 0, "end": 4},
        },
    )
    socketio.sleep(0)

    received_conflicts = [
        event
        for event in (sio_one.get_received() + sio_two.get_received())
        if event["name"] == "conflict"
    ]

    assert received_conflicts, "Expected conflict notifications when overlapping edits occur"

    sio_one.disconnect()
    sio_two.disconnect()
