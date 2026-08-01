from app.models.user import PlanType, User

from test_auth_and_profile import login_user, register_user


def test_launch_readiness_endpoint_available_for_founder(client, db_session):
    register_user(client)
    user = db_session.query(User).filter(User.email == "founder@example.com").first()
    user.plan = PlanType.founder
    db_session.commit()

    token = login_user(client)
    headers = {"Authorization": f"Bearer {token}"}

    response = client.get("/api/launch/readiness", headers=headers)
    assert response.status_code == 200, response.text
    payload = response.json()
    assert "status" in payload
    assert "checks" in payload
    assert "next_actions" in payload
