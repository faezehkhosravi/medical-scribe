from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_auth_signup_route_exists_and_initially_requires_body_validation():
    response = client.post("/api/auth/signup", json={
        "username": "alice",
        "password": "secret",
        "role": "clinician",
    })
    assert response.status_code in {200, 201, 409}


def test_refresh_route_requires_token_body():
    response = client.post("/api/auth/refresh", json={"refresh_token": ""})
    assert response.status_code == 401


def test_records_routes_require_authentication_header():
    response = client.get("/api/records/")
    assert response.status_code == 401
