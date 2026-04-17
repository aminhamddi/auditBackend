"""Service ML Classifier pour classification XGBoost.

Ce service charge le modèle XGBoost entraîné et fournit
des prédictions de catégories pour les commentaires d'audit.

Utilisé comme fallback quand la confiance du système rule-based est faible.
"""

import os
import pickle
import re
from typing import Dict, Optional

# Flags de disponibilité
ML_AVAILABLE = False

# Modèles chargés
classifier = None
vectorizer = None
mlb = None


def _load_ml_models():
    """Charger les modèles ML sauvegardés."""
    global ML_AVAILABLE, classifier, vectorizer, mlb

    model_dir = os.path.join(os.path.dirname(__file__), "..", "..", "models")
    model_path = os.path.join(model_dir, "xgboost_classifier.pkl")
    vectorizer_path = os.path.join(model_dir, "tfidf_vectorizer.pkl")
    mlb_path = os.path.join(model_dir, "mlb.pkl")

    try:
        if (
            os.path.exists(model_path)
            and os.path.exists(vectorizer_path)
            and os.path.exists(mlb_path)
        ):
            with open(model_path, "rb") as f:
                classifier = pickle.load(f)
            with open(vectorizer_path, "rb") as f:
                vectorizer = pickle.load(f)
            with open(mlb_path, "rb") as f:
                mlb = pickle.load(f)
            ML_AVAILABLE = True
        else:
            ML_AVAILABLE = False
    except Exception:
        ML_AVAILABLE = False
        classifier = None
        vectorizer = None
        mlb = None


# Charger les modèles au démarrage
_load_ml_models()


class MLClassifier:
    """Classifieur ML pour les commentaires d'audit."""

    def __init__(self):
        """Initialiser le classifieur."""
        self.available = ML_AVAILABLE

    def preprocess_text(self, text: str) -> str:
        """Prétraiter le texte.

        Args:
            text: Texte brut

        Returns:
            Texte nettoyé
        """
        if not text:
            return ""

        text = text.lower()
        text = re.sub(r"[^a-zàâäéèêëïîôöùûüç\s]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()

        return text

    def predict(self, text: str, threshold: float = 0.2) -> Optional[Dict]:
        """Prédire les catégories d'un texte.

        Args:
            text: Texte à classifier
            threshold: Seuil de confiance minimum

        Returns:
            Dict avec catégories et confiances, ou None si indisponible
        """
        if not self.available or classifier is None:
            return None

        try:
            preprocessed = self.preprocess_text(text)
            if not preprocessed:
                return None

            X = vectorizer.transform([preprocessed])
            probas = classifier.predict_proba(X)[0]

            categories = []
            confiances = {}
            for i, prob in enumerate(probas):
                if prob >= threshold:
                    cat = mlb.classes_[i]
                    categories.append(cat)
                    confiances[cat] = round(float(prob), 3)

            # Prendre au moins la catégorie avec la plus haute proba
            if not categories:
                max_idx = probas.argmax()
                categories = [mlb.classes_[max_idx]]
                confiances = {mlb.classes_[max_idx]: round(float(probas[max_idx]), 3)}

            # Confiance globale: moyenne des probabilités des catégories sélectionnées
            if confiances:
                global_confidence = sum(confiances.values()) / len(confiances)
            else:
                global_confidence = 0.0

            return {
                "categories": categories[:2],  # Max 2 catégories
                "confiances": confiances,
                "confiance": round(global_confidence, 2),
            }

        except Exception:
            return None

    def is_available(self) -> bool:
        """Vérifier si le modèle ML est disponible."""
        return self.available


# Instance globale singleton
ml_classifier = MLClassifier()
