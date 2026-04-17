"""Test de performance du pipeline NLP hybride.

Évalue le F1-score sur les données synthétiques et originales :
1. Rule-Based seul
2. Sklearn seul
3. Hybrid Ensemble (config runtime)

Usage:
    python -m scripts.test_nlp_performance
"""

import json
import os
import sys

sys.path.append(
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)

import numpy as np
from sklearn.metrics import f1_score, classification_report

# Catégories
LABELS = ["Maintenance", "Qualité", "Sécurité", "Formation", "Organisation"]
CAT_TO_ID = {label: i for i, label in enumerate(LABELS)}
__test__ = False


def load_all_data():
    """Charger toutes les données de test."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    synthetic_path = os.path.join(
        base_dir, "data", "nlp_training", "synthetic_data.json"
    )
    original_path = os.path.join(
        base_dir, "data", "nlp_training", "audit_training_data.json"
    )

    texts = []
    true_labels = []

    # Données synthétiques
    if os.path.exists(synthetic_path):
        with open(synthetic_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for s in data["samples"]:
            texts.append(s["text"])
            vec = [0] * len(LABELS)
            for cat in s["categories"]:
                if cat in CAT_TO_ID:
                    vec[CAT_TO_ID[cat]] = 1
            true_labels.append(vec)

    # Données originales
    if os.path.exists(original_path):
        with open(original_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for s in data["samples"]:
            texts.append(s["audit_point"])
            vec = [0] * len(LABELS)
            for cat in s["categories"]:
                if cat in CAT_TO_ID:
                    vec[CAT_TO_ID[cat]] = 1
            true_labels.append(vec)

    return texts, np.array(true_labels)


def categories_to_vec(categories):
    """Convertir une liste de catégories en vecteur binaire."""
    vec = [0] * len(LABELS)
    for cat in categories:
        if cat in CAT_TO_ID:
            vec[CAT_TO_ID[cat]] = 1
    return vec


def evaluate_rule_based(texts, y_true):
    """Tester le système Rule-Based seul."""
    from app.services.nlp_service import NLPService

    # Créer une instance fraîche sans ML
    service = NLPService()

    y_pred = []
    for text in texts:
        clean_text = service.preprocess(text)
        keywords = service.extract_keywords(clean_text)
        categories = service.classify_problem(clean_text, keywords)
        y_pred.append(categories_to_vec(categories))

    y_pred = np.array(y_pred)
    f1 = f1_score(y_true, y_pred, average="macro", zero_division=0)
    return f1, y_pred


def evaluate_sklearn_only(texts, y_true):
    """Tester le classifieur sklearn seul."""
    from app.services.sklearn_classifier import sklearn_classifier

    if not sklearn_classifier.is_available():
        print("  [SKIP] Modèle sklearn non disponible")
        return None, None

    y_pred = []
    for text in texts:
        result = sklearn_classifier.predict(text)
        if result and "categories" in result:
            y_pred.append(categories_to_vec(result["categories"]))
        else:
            y_pred.append([0] * len(LABELS))

    y_pred = np.array(y_pred)
    f1 = f1_score(y_true, y_pred, average="macro", zero_division=0)
    return f1, y_pred


def evaluate_hybrid(texts, y_true):
    """Tester le pipeline hybride complet (ensemble)."""
    from app.services.nlp_service import nlp_service

    y_pred = []
    ml_used_count = 0
    for text in texts:
        result = nlp_service.analyze(text)
        if result and "categories" in result:
            y_pred.append(categories_to_vec(result["categories"]))
            if result.get("ml_used", False):
                ml_used_count += 1
        else:
            y_pred.append([0] * len(LABELS))

    y_pred = np.array(y_pred)
    f1 = f1_score(y_true, y_pred, average="macro", zero_division=0)
    return f1, y_pred, ml_used_count


def main():
    from app.config import settings

    print("=" * 60)
    print("TEST DE PERFORMANCE NLP")
    print("=" * 60)

    texts, y_true = load_all_data()
    print(f"\nTotal échantillons: {len(texts)}")

    # 1. Rule-Based seul
    print("\n--- 1. Rule-Based seul ---")
    f1_rb, y_pred_rb = evaluate_rule_based(texts, y_true)
    print(f"  F1-macro: {f1_rb:.4f}")
    print(
        classification_report(y_true, y_pred_rb, target_names=LABELS, zero_division=0)
    )

    # 2. Sklearn seul
    print("--- 2. Sklearn seul ---")
    f1_sk, y_pred_sk = evaluate_sklearn_only(texts, y_true)
    if f1_sk is not None:
        print(f"  F1-macro: {f1_sk:.4f}")
        print(
            classification_report(
                y_true, y_pred_sk, target_names=LABELS, zero_division=0
            )
        )

    # 3. Hybrid ensemble
    print(
        f"--- 3. Hybrid Ensemble (Rule-Based {settings.NLP_RULE_WEIGHT:.0%} + "
        f"Sklearn {settings.NLP_ML_WEIGHT:.0%}, seuil {settings.NLP_SK_THRESHOLD}) ---"
    )
    f1_hy, y_pred_hy, ml_count = evaluate_hybrid(texts, y_true)
    print(f"  F1-macro: {f1_hy:.4f}")
    print(f"  ML utilisé: {ml_count}/{len(texts)} ({ml_count / len(texts) * 100:.1f}%)")
    print(
        classification_report(y_true, y_pred_hy, target_names=LABELS, zero_division=0)
    )

    # Résumé
    print("=" * 60)
    print("RÉSUMÉ COMPARATIF")
    print("=" * 60)
    print("  Ancien XGBoost:                F1 = 0.5400")
    print(f"  Rule-Based amélioré:           F1 = {f1_rb:.4f}")
    if f1_sk is not None:
        print(f"  Sklearn seul:                  F1 = {f1_sk:.4f}")
    print(f"  Hybrid Ensemble:               F1 = {f1_hy:.4f}")
    print("=" * 60)


if __name__ == "__main__":
    main()
