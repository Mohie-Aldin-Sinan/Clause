from app.models.user import PlanType, User

from test_auth_and_profile import login_user, register_user


def test_analytics_overview_available_for_founder(client, db_session):
    register_user(client)
    user = db_session.query(User).filter(User.email == "founder@example.com").first()
    user.plan = PlanType.founder
    db_session.commit()

    token = login_user(client)
    headers = {"Authorization": f"Bearer {token}"}

    response = client.get("/api/analytics/overview", headers=headers)
    assert response.status_code == 200, response.text
    payload = response.json()
    assert "contracts_total" in payload
    assert "ai_metrics" in payload
    assert "recent_activity" in payload
