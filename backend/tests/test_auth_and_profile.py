def register_user(client, email="founder@example.com", password="password123"):
    response = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": password,
            "full_name": "Founder User",
            "company_name": "Clause Labs",
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def login_user(client, email="founder@example.com", password="password123"):
    response = client.post(
        "/api/auth/login",
        data={"username": email, "password": password},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def test_register_login_and_profile_update(client):
    registered = register_user(client)
    assert registered["email"] == "founder@example.com"
    assert registered["plan"] == "free"

    token = login_user(client)
    headers = {"Authorization": f"Bearer {token}"}

    me_response = client.get("/api/auth/me", headers=headers)
    assert me_response.status_code == 200
    assert me_response.json()["company_name"] == "Clause Labs"

    update_response = client.put(
        "/api/auth/me",
        headers=headers,
        json={"full_name": "Updated Founder", "company_name": "Clause AI"},
    )
    assert update_response.status_code == 200
    payload = update_response.json()
    assert payload["full_name"] == "Updated Founder"
    assert payload["company_name"] == "Clause AI"
