"""Service Sklearn Classifier pour classification NLP légère.

Charge le pipeline TF-IDF + LogisticRegression entraîné par
scripts/train_sklearn_classifier.py.

RAM: < 5 MB (vs 2.5 GB pour CamemBERT).
Inférence: < 1 ms par commentaire.
"""

import os
import pickle
from typing import Dict, Optional

# Flags de disponibilité
SKLEARN_AVAILABLE = False
_pipeline = None
_mlb = None

LABELS = ["Maintenance", "Qualité", "Sécurité", "Formation", "Organisation"]


def _load_sklearn_model():
    """Charger le pipeline sklearn entraîné."""
    global SKLEARN_AVAILABLE, _pipeline, _mlb

    models_dir = os.path.join(os.path.dirname(__file__), "..", "..", "models")
    pipeline_path = os.path.join(models_dir, "sklearn_classifier.pkl")
    mlb_path = os.path.join(models_dir, "sklearn_mlb.pkl")

    try:
        if os.path.exists(pipeline_path) and os.path.exists(mlb_path):
            with open(pipeline_path, "rb") as f:
                _pipeline = pickle.load(f)
            with open(mlb_path, "rb") as f:
                _mlb = pickle.load(f)
            SKLEARN_AVAILABLE = True
        else:
            SKLEARN_AVAILABLE = False
    except Exception:
        SKLEARN_AVAILABLE = False
        _pipeline = None
        _mlb = None


# Charger au démarrage du module
_load_sklearn_model()


class SklearnClassifier:
    """Classifieur sklearn léger pour commentaires d'audit."""

    def __init__(self):
        self.available = SKLEARN_AVAILABLE

    def predict(
        self,
        text: str,
        threshold: float = 0.55,
        force_best: bool = True,
        max_categories: int = 2,
    ) -> Optional[Dict]:
        """Prédire les catégories d'un texte.

        Args:
            text: Texte à classifier
            threshold: Seuil de confiance pour les probabilités

        Returns:
            Dict avec categories, confiances, confiance globale
        """
        if not self.available or _pipeline is None or _mlb is None:
            return None

        try:
            # Obtenir les probabilités via decision_function ou predict_proba
            probas = _pipeline.decision_function([text])[0]

            # Normaliser les scores en [0, 1] via sigmoid
            import numpy as np

            probas_norm = 1 / (1 + np.exp(-probas))

            categories = []
            confiances = {}

            for i, prob in enumerate(probas_norm):
                label = _mlb.classes_[i]
                if float(prob) >= threshold:
                    categories.append(label)
                    confiances[label] = round(float(prob), 3)

            # Prendre au moins la meilleure catégorie si demandé
            if not categories and force_best:
                max_idx = int(np.argmax(probas_norm))
                max_label = _mlb.classes_[max_idx]
                categories = [max_label]
                confiances = {max_label: round(float(probas_norm[max_idx]), 3)}

            # Limiter le nombre de catégories
            if len(categories) > max_categories:
                sorted_cats = sorted(
                    confiances.items(), key=lambda x: x[1], reverse=True
                )[:max_categories]
                categories = [c for c, _ in sorted_cats]
                confiances = {c: s for c, s in sorted_cats}

            all_confiances = {
                _mlb.classes_[i]: round(float(probas_norm[i]), 3)
                for i in range(len(_mlb.classes_))
            }

            global_confidence = (
                sum(confiances.values()) / len(confiances) if confiances else 0.0
            )

            return {
                "categories": categories,
                "confiances": confiances,
                "all_confiances": all_confiances,
                "confiance": round(global_confidence, 2),
            }

        except Exception:
            return None

    def is_available(self) -> bool:
        """Vérifier si le modèle sklearn est chargé."""
        return self.available


# Singleton
sklearn_classifier = SklearnClassifier()
