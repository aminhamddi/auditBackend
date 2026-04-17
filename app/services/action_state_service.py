"""Service de transition d'etat des actions correctives."""

from typing import Tuple


TRANSITIONS = {
    "accept": {"from": {"ouverte"}, "to": "en_cours"},
    "close": {"from": {"en_cours"}, "to": "fermee"},
    "reject": {"from": {"ouverte", "en_cours"}, "to": "rejetee"},
}


def validate_action_transition(current_status: str, transition: str) -> Tuple[bool, str]:
    """Valider une transition de statut d'action.

    Args:
        current_status: Statut actuel de l'action
        transition: Transition demandee (accept|close|reject)

    Returns:
        Tuple (is_valid, error_message)
    """
    if transition not in TRANSITIONS:
        return False, "Transition invalide"

    rule = TRANSITIONS[transition]
    if current_status not in rule["from"]:
        if transition == "accept":
            return False, "Seules les actions ouvertes peuvent etre acceptees"
        if transition == "close":
            return False, "Seules les actions en cours peuvent etre cloturees"
        if transition == "reject":
            return False, "Impossible de rejeter une action cloturee"
        return False, "Transition non autorisee"

    return True, ""


def apply_action_transition(action, transition: str) -> Tuple[bool, str]:
    """Appliquer une transition sur une action.

    Args:
        action: Instance ActionCorrective
        transition: Transition demandee

    Returns:
        Tuple (is_applied, error_message)
    """
    is_valid, error = validate_action_transition(action.statut, transition)
    if not is_valid:
        return False, error

    action.statut = TRANSITIONS[transition]["to"]
    return True, ""
