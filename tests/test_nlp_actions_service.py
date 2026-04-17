"""Tests service NLP actions - generation et idempotence."""

from app.services.nlp_actions_service import (
    build_ai_identity_key,
    generate_nlp_actions_for_audit,
)
from app.models.action_corrective import ActionCorrective


def test_identity_key_is_deterministic():
    """La cle d'identite doit etre stable pour les memes entrees."""
    k1 = build_ai_identity_key(1, 2, "Maintenance", "Reparation scanner")
    k2 = build_ai_identity_key(1, 2, "Maintenance", "Reparation scanner")
    assert k1 == k2


def test_identity_key_changes_when_content_changes():
    """La cle doit changer si le titre/action change."""
    k1 = build_ai_identity_key(1, 2, "Maintenance", "Reparation scanner")
    k2 = build_ai_identity_key(1, 2, "Maintenance", "Calibration scanner")
    assert k1 != k2


def test_identity_key_different_audit_ids():
    """La cle doit differer pour differents audits."""
    k1 = build_ai_identity_key(1, 2, "Maintenance", "Reparation scanner")
    k2 = build_ai_identity_key(2, 2, "Maintenance", "Reparation scanner")
    assert k1 != k2


def test_identity_key_case_insensitive():
    """La cle doit etre case-insensitive pour le titre."""
    k1 = build_ai_identity_key(1, 2, "Maintenance", "REPARATION SCANNER")
    k2 = build_ai_identity_key(1, 2, "Maintenance", "reparation scanner")
    assert k1 == k2


def test_identity_key_whitespace_insensitive():
    """La cle doit ignorer les espaces autour du titre."""
    k1 = build_ai_identity_key(1, 2, "Maintenance", "  Reparation scanner  ")
    k2 = build_ai_identity_key(1, 2, "Maintenance", "Reparation scanner")
    assert k1 == k2
