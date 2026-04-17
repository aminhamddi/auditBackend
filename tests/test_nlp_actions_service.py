"""Tests utilitaires service NLP actions."""

from app.services.nlp_actions_service import build_ai_identity_key


def test_identity_key_is_deterministic():
    """La clé d'identité doit être stable pour les mêmes entrées."""
    k1 = build_ai_identity_key(1, 2, "Maintenance", "Réparation scanner")
    k2 = build_ai_identity_key(1, 2, "Maintenance", "Réparation scanner")
    assert k1 == k2


def test_identity_key_changes_when_content_changes():
    """La clé doit changer si le titre/action change."""
    k1 = build_ai_identity_key(1, 2, "Maintenance", "Réparation scanner")
    k2 = build_ai_identity_key(1, 2, "Maintenance", "Calibration scanner")
    assert k1 != k2
