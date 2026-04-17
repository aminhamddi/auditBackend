"""Tests transitions des actions correctives."""

from app.services.action_state_service import (
    validate_action_transition,
    apply_action_transition,
    TRANSITIONS,
)


class DummyAction:
    """Objet simple pour tester les transitions sans DB."""

    def __init__(self, statut):
        self.statut = statut


def test_validate_accept_from_open():
    """Une action ouverte peut etre acceptee."""
    ok, _ = validate_action_transition("ouverte", "accept")
    assert ok is True


def test_validate_accept_from_en_cours_fails():
    """Une action en cours ne peut pas etre acceptee (deja acceptee)."""
    ok, msg = validate_action_transition("en_cours", "accept")
    assert ok is False


def test_validate_accept_from_fermee_fails():
    """Une action fermee ne peut pas etre acceptee."""
    ok, msg = validate_action_transition("fermee", "accept")
    assert ok is False


def test_validate_accept_from_rejetee_fails():
    """Une action rejetee ne peut pas etre acceptee."""
    ok, msg = validate_action_transition("rejetee", "accept")
    assert ok is False


def test_validate_close_from_en_cours():
    """Une action en cours peut etre cloturee."""
    ok, _ = validate_action_transition("en_cours", "close")
    assert ok is True


def test_validate_close_from_open_fails():
    """Une action ouverte ne peut pas etre cloturee directement."""
    ok, msg = validate_action_transition("ouverte", "close")
    assert ok is False
    assert "cours" in msg


def test_validate_close_from_fermee_fails():
    """Une action fermee ne peut pas etre cloturee deux fois."""
    ok, msg = validate_action_transition("fermee", "close")
    assert ok is False


def test_validate_close_from_rejetee_fails():
    """Une action rejetee ne peut pas etre cloturee."""
    ok, msg = validate_action_transition("rejetee", "close")
    assert ok is False


def test_validate_reject_from_ouverte():
    """Une action ouverte peut etre rejetee."""
    ok, _ = validate_action_transition("ouverte", "reject")
    assert ok is True


def test_validate_reject_from_en_cours():
    """Une action en cours peut etre rejetee."""
    ok, _ = validate_action_transition("en_cours", "reject")
    assert ok is True


def test_validate_reject_from_fermee_fails():
    """Une action fermee ne peut pas etre rejetee."""
    ok, msg = validate_action_transition("fermee", "reject")
    assert ok is False


def test_validate_reject_from_rejetee_fails():
    """Une action deja rejetee ne peut pas etre rejetee a nouveau."""
    ok, msg = validate_action_transition("rejetee", "reject")
    assert ok is False


def test_validate_invalid_transition():
    """Une transition invalide doit echouer."""
    ok, msg = validate_action_transition("ouverte", "invalid")
    assert ok is False
    assert "invalide" in msg


def test_apply_accept_sets_status():
    """L'acceptation met bien le statut a en_cours."""
    action = DummyAction("ouverte")
    ok, _ = apply_action_transition(action, "accept")
    assert ok is True
    assert action.statut == "en_cours"


def test_apply_close_sets_status():
    """La cloture met bien le statut a fermee."""
    action = DummyAction("en_cours")
    ok, _ = apply_action_transition(action, "close")
    assert ok is True
    assert action.statut == "fermee"


def test_apply_reject_sets_status():
    """Le rejet met bien le statut a rejetee."""
    action = DummyAction("en_cours")
    ok, _ = apply_action_transition(action, "reject")
    assert ok is True
    assert action.statut == "rejetee"


def test_apply_invalid_transition_keeps_status():
    """Une transition invalide ne modifie pas le statut."""
    action = DummyAction("ouverte")
    ok, msg = apply_action_transition(action, "close")
    assert ok is False
    assert action.statut == "ouverte"


def test_transitions_defined_for_all_states():
    """Toutes les transitions doivent avoir les champs from et to."""
    for transition, rule in TRANSITIONS.items():
        assert "from" in rule
        assert "to" in rule
        assert isinstance(rule["from"], set)


def test_transition_flow_complete():
    """Test du flux complet: ouverte -> accept -> close."""
    action = DummyAction("ouverte")

    ok1, _ = apply_action_transition(action, "accept")
    assert ok1 is True
    assert action.statut == "en_cours"

    ok2, _ = apply_action_transition(action, "close")
    assert ok2 is True
    assert action.statut == "fermee"


def test_transition_flow_reject():
    """Test du flux alternatif: ouverte -> reject."""
    action = DummyAction("ouverte")

    ok, _ = apply_action_transition(action, "reject")
    assert ok is True
    assert action.statut == "rejetee"


def test_transition_flow_reject_from_en_cours():
    """Test du flux alternatif: en_cours -> reject."""
    action = DummyAction("en_cours")

    ok, _ = apply_action_transition(action, "reject")
    assert ok is True
    assert action.statut == "rejetee"
