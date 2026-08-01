from test_auth_and_profile import login_user, register_user


def upgrade_to_founder_plan(db_session, email="founder@example.com"):
    from app.models.user import User

    user = db_session.query(User).filter(User.email == email).first()
    user.plan = "founder"
    db_session.commit()
    db_session.refresh(user)
    return user


def test_playbook_rule_crud_and_suggestions(client, db_session):
    register_user(client)
    upgrade_to_founder_plan(db_session)

    token = login_user(client)
    headers = {"Authorization": f"Bearer {token}"}

    create_response = client.post(
        "/api/playbook/",
        headers=headers,
        json={
            "clause_type": "Cap On Liability",
            "condition": "risk_above",
            "threshold": 0.5,
            "action": "Escalate for founder review",
        },
    )
    assert create_response.status_code == 200, create_response.text
    created_rule = create_response.json()
    assert created_rule["clause_type"] == "Cap On Liability"

    list_response = client.get("/api/playbook/", headers=headers)
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1

    update_response = client.put(
        f"/api/playbook/{created_rule['id']}",
        headers=headers,
        json={"is_active": False, "action": "Archive for now"},
    )
    assert update_response.status_code == 200
    assert update_response.json()["is_active"] is False

    suggestions_response = client.get("/api/playbook/suggestions", headers=headers)
    assert suggestions_response.status_code == 200
    assert suggestions_response.json() == []

    delete_response = client.delete(
        f"/api/playbook/{created_rule['id']}",
        headers=headers,
    )
    assert delete_response.status_code == 200
    assert delete_response.json()["status"] == "deleted"
