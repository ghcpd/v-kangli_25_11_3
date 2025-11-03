from flask import url_for


def test_registration_and_login_flow(app_module, client):
    response = client.post(
        "/register",
        data={"username": "carol", "password": "secret"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"CollabDocs" in response.data

    client.get(url_for("logout"), follow_redirects=True)

    login_response = client.post(
        "/login",
        data={"username": "carol", "password": "secret"},
        follow_redirects=True,
    )
    assert login_response.status_code == 200
    assert b"Hi, carol" in login_response.data

    client.get(url_for("logout"), follow_redirects=True)

    bad_login = client.post(
        "/login",
        data={"username": "carol", "password": "wrong"},
        follow_redirects=True,
    )
    assert b"Invalid credentials" in bad_login.data
