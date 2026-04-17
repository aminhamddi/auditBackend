"""Tests transitions des actions correctives."""

from app.services.action_state_service import (
    validate_action_transition,
    apply_action_transition,
)


class DummyAction:
    """Objet simple pour tester les transitions sans DB."""

    def __init__(self, statut):
        self.statut = statut


def test_validate_accept_from_open():
    """Une action ouverte peut être acceptée."""
    ok, _ = validate_action_transition("ouverte", "accept")
    assert ok is True


def test_validate_close_from_open_fails():
    """Une action ouverte ne peut pas être clôturée directement."""
    ok, msg = validate_action_transition("ouverte", "close")
    assert ok is False
    assert "cours" in msg


def test_apply_reject_sets_status():
    """Le rejet met bien le statut à rejetee."""
    action = DummyAction("en_cours")
    ok, _ = apply_action_transition(action, "reject")
    assert ok is True
    assert action.statut == "rejetee"
