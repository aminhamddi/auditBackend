"""Tests authentification."""
from fastapi.testclient import TestClient
from uuid import uuid4
from app.main import app

client = TestClient(app)


def test_register_user():
    """Test création utilisateur."""
    email = f"test-{uuid4().hex[:8]}@example.com"
    response = client.post("/api/auth/register", json={
        "email": email,
        "password": "test123",
        "nom": "Test User",
        "role": "auditeur",
        "plant": "Sousse"
    })
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == email
    assert "password" not in data


def test_login_success():
    """Test login avec credentials corrects."""
    email = f"login-{uuid4().hex[:8]}@example.com"
    # D'abord créer un utilisateur
    client.post("/api/auth/register", json={
        "email": email,
        "password": "test123",
        "nom": "Login Test",
        "role": "auditeur",
        "plant": "Sousse"
    })
    
    # Tenter login
    response = client.post("/api/auth/login", json={
        "email": email,
        "password": "test123"
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password():
    """Test login avec mauvais mot de passe."""
    email = f"wrong-pass-{uuid4().hex[:8]}@example.com"
    client.post("/api/auth/register", json={
        "email": email,
        "password": "test123",
        "nom": "Wrong Password Test",
        "role": "auditeur",
        "plant": "Sousse"
    })

    response = client.post("/api/auth/login", json={
        "email": email,
        "password": "wrongpassword"
    })
    assert response.status_code == 401


def test_protected_route_without_token():
    """Test route protégée sans token."""
    response = client.get("/api/auth/me")
    assert response.status_code == 401
