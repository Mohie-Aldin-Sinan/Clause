from test_auth_and_profile import login_user, register_user


def test_recent_audit_events_available(client):
    register_user(client)
    token = login_user(client)
    headers = {"Authorization": f"Bearer {token}"}

    update_response = client.put(
        "/api/auth/me",
        headers=headers,
        json={"full_name": "Audited Founder"},
    )
    assert update_response.status_code == 200

    audit_response = client.get("/api/audit/events", headers=headers)
    assert audit_response.status_code == 200, audit_response.text
    events = audit_response.json()
    assert len(events) >= 2
    actions = {event["action"] for event in events}
    assert "user.logged_in" in actions
    assert "user.profile_updated" in actions
