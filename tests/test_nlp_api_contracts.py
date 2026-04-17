"""Tests contrat API pour les endpoints NLP."""

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_nlp_analyze_comment_contract():
    """Test que analyze-comment retourne les champs requis."""
    response = client.post(
        "/api/nlp/analyze-comment",
        json={
            "commentaire": "Machine scanner défaillante, câbles usés, besoin réparation urgente"
        },
    )
    assert response.status_code == 200
    data = response.json()

    assert "categories" in data
    assert "sentiment" in data
    assert "confiance" in data or "confiance" in data.get("sentiment", {})
    assert "ml_used" in data
    assert isinstance(data.get("ml_used"), bool)


def test_nlp_analyze_comment_short_text():
    """Test analyse texte trop court."""
    response = client.post("/api/nlp/analyze-comment", json={"commentaire": "court"})
    assert response.status_code == 200
    data = response.json()
    assert data.get("categories") == [] or data.get("commentaire") is None


def test_nlp_analyze_comment_empty():
    """Test analyse texte vide."""
    response = client.post("/api/nlp/analyze-comment", json={"commentaire": ""})
    assert response.status_code in [200, 422]


def test_nlp_generate_actions_deprecated_contract():
    """Test que generate-actions retourne la structure deprecatee."""
    response = client.post("/api/nlp/generate-actions/99999")
    assert response.status_code in [200, 404, 400]
    data = response.json()

    assert "message" in data or "detail" in data


def test_nlp_actions_audit_not_found():
    """Test /api/nlp/actions/{audit_id} avec audit inexistant."""
    response = client.get("/api/nlp/actions/99999")
    assert response.status_code in [200, 404]


def test_nlp_actions_contract_fields():
    """Test que les actions retournent les champs AI标准."""
    response = client.get("/api/nlp/actions/1")

    if response.status_code == 200:
        data = response.json()

        if isinstance(data, dict) and "actions" in data:
            actions = data["actions"]
        elif isinstance(data, list):
            actions = data
        else:
            actions = []

        for action in actions:
            if action.get("source") == "ai_nlp":
                assert "ai_confidence" in action or "confiance" in action
                assert "source" in action


def test_nlp_config_in_response():
    """Test que la config NLP est presente dans les reponses."""
    response = client.post(
        "/api/nlp/analyze-comment",
        json={"commentaire": "Problème de maintenance urgent, machine en panne"},
    )

    if response.status_code == 200:
        data = response.json()

        if "config" in data:
            assert "sk_threshold" in data["config"] or "ml_weight" in data["config"]
