import time


def test_document_update_creates_history(app_module, client, socketio, login_user):
    login_user()

    sio_client = socketio.test_client(app_module.app, flask_test_client=client)
    assert sio_client.is_connected()

    sio_client.emit("join_document", {})
    sio_client.get_received()

    sio_client.emit(
        "edit_document",
        {"content": "Hello world", "cursorStart": 0, "cursorEnd": 5},
    )
    # Flush events
    sio_client.get_received()

    with app_module.app.app_context():
        document = app_module.DocumentState.query.first()
        assert document.content == "Hello world"
        assert document.version == 1
        versions = app_module.DocumentVersion.query.all()
        assert len(versions) == 1
        assert versions[0].editor.username == "alice"
        assert "Hello world" in versions[0].content


def test_conflict_event_emitted_for_overlap(app_module, socketio):
    app = app_module.app

    client_alice = app.test_client()
    client_bob = app.test_client()

    client_alice.post(
        "/register",
        data={"username": "alice", "password": "pw"},
        follow_redirects=True,
    )
    client_bob.post(
        "/register",
        data={"username": "bob", "password": "pw"},
        follow_redirects=True,
    )

    sio_alice = socketio.test_client(app, flask_test_client=client_alice)
    sio_bob = socketio.test_client(app, flask_test_client=client_bob)

    sio_alice.emit("join_document", {})
    sio_bob.emit("join_document", {})
    sio_alice.get_received()
    sio_bob.get_received()

    sio_alice.emit(
        "edit_document",
        {"content": "Shared text", "cursorStart": 0, "cursorEnd": 6},
    )
    sio_alice.get_received()

    sio_bob.emit(
        "edit_document",
        {"content": "Shared text updated", "cursorStart": 0, "cursorEnd": 6},
    )

    events_bob = sio_bob.get_received()
    conflict_events = [event for event in events_bob if event["name"] == "conflict"]
    assert conflict_events, "Expected a conflict event to be broadcast"
    payload = conflict_events[0]["args"][0]
    assert set(payload["users"]) == {"alice", "bob"}
    assert payload["range"][0] <= 0
    assert payload["range"][1] >= 6

    with app.app_context():
        document = app_module.DocumentState.query.first()
        assert document.content == "Shared text updated"
        assert document.version == 2


def test_version_history_retains_last_ten_entries(app_module, socketio):
    app = app_module.app
    client = app.test_client()

    client.post(
        "/register",
        data={"username": "alice", "password": "pw"},
        follow_redirects=True,
    )

    sio = socketio.test_client(app, flask_test_client=client)
    sio.emit("join_document", {})
    sio.get_received()

    for idx in range(12):
        sio.emit(
            "edit_document",
            {
                "content": f"Entry {idx}",
                "cursorStart": 0,
                "cursorEnd": len(f"Entry {idx}"),
            },
        )
        sio.get_received()
        # Ensure separate timestamps
        time.sleep(0.01)

    with app.app_context():
        versions = app_module.DocumentVersion.query.order_by(app_module.DocumentVersion.timestamp.desc()).all()
        assert len(versions) == 10
        newest = versions[0]
        oldest = versions[-1]
        assert newest.content == "Entry 11"
        assert oldest.content == "Entry 2"
