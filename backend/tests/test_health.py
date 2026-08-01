def test_basic_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["project"]
    assert payload["status"] in {"ok", "degraded"}


def test_liveness_endpoint(client):
    response = client.get("/health/live")
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "alive"


def test_runtime_endpoint(client):
    response = client.get("/health/runtime")
    assert response.status_code == 200, response.text
    payload = response.json()
    assert "environment" in payload
    assert "warnings" in payload


def test_readiness_endpoint_exists(client):
    response = client.get("/health/ready")
    assert response.status_code in {200, 503}, response.text
    payload = response.json()
    assert payload["status"] in {"ok", "degraded", "error"}
    assert "services" in payload
