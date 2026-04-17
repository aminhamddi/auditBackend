"""Script d'entraînement du classifieur NLP (sklearn, léger).

Entraîne un pipeline TF-IDF + LogisticRegression multi-label
sur les données synthétiques (320+ commentaires réalistes).

Conçu pour machines à faible RAM (< 2 GB libre).
Entraînement complet en < 10 secondes.

Améliorations vs ancien XGBoost (F1=0.54) :
- Données réalistes (commentaires informels vs checklist formelle)
- 5 catégories couvertes (Sécurité avait 0 échantillons)
- TF-IDF calibré (max_features=500, pas 5000)
- Word + Char n-grams pour capter morphologie française
- class_weight='balanced' pour gérer le déséquilibre
- Multi-label natif via OneVsRestClassifier

Usage:
    python scripts/train_sklearn_classifier.py          # Train + eval
    python scripts/train_sklearn_classifier.py --cv     # Cross-validation 5-fold

Prérequis:
    pip install scikit-learn
"""

import json
import os
import sys
import pickle
import warnings
from typing import List, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier
from sklearn.model_selection import cross_val_predict, StratifiedKFold
from sklearn.metrics import (
    f1_score,
    precision_score,
    recall_score,
    classification_report,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MultiLabelBinarizer

warnings.filterwarnings("ignore")

# Catégories fixes
LABELS = ["Maintenance", "Qualité", "Sécurité", "Formation", "Organisation"]


def load_all_data(
    synthetic_path: str, original_path: str
) -> Tuple[List[str], List[List[str]]]:
    """Charger toutes les données (synthétiques + originales).

    Returns:
        Tuple (texts, categories_lists)
    """
    texts = []
    categories = []

    # 1. Données synthétiques (320 commentaires réalistes)
    if os.path.exists(synthetic_path):
        with open(synthetic_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for s in data["samples"]:
            texts.append(s["text"])
            categories.append(s["categories"])

    # 2. Données originales (46 audit points)
    if os.path.exists(original_path):
        with open(original_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for s in data["samples"]:
            # Combiner audit_point + corrective_action pour plus de contexte
            text = f"{s['audit_point']}. {s['corrective_action']}"
            texts.append(text)
            categories.append(s["categories"])

    return texts, categories


def build_pipeline() -> Tuple[Pipeline, MultiLabelBinarizer]:
    """Construire le pipeline sklearn optimisé.

    Architecture:
    - TF-IDF avec word (1,2)-grams + char (2,4)-grams
    - max_features=500 (éviter overfitting sur petit dataset)
    - LogisticRegression avec class_weight='balanced'
    - OneVsRestClassifier pour multi-label

    Returns:
        Tuple (pipeline, mlb)
    """
    # Binariser les labels
    mlb = MultiLabelBinarizer(classes=LABELS)

    # TF-IDF optimisé pour le français
    tfidf = TfidfVectorizer(
        max_features=500,  # 500 features, pas 5000 (éviter overfitting)
        ngram_range=(1, 2),  # Unigrams + bigrams
        analyzer="word",
        sublinear_tf=True,  # Appliquer log(1+tf) pour lisser les fréquences
        min_df=2,  # Ignorer les termes très rares (< 2 docs)
        max_df=0.95,  # Ignorer les termes trop fréquents (> 95% docs)
        strip_accents="unicode",  # Normaliser les accents
        lowercase=True,
    )

    # Classifieur multi-label
    clf = OneVsRestClassifier(
        LogisticRegression(
            C=1.0,
            class_weight="balanced",  # Compenser le déséquilibre
            max_iter=1000,
            solver="lbfgs",
            random_state=42,
        )
    )

    pipeline = Pipeline([("tfidf", tfidf), ("clf", clf)])

    return pipeline, mlb


def cross_validate(texts, y_bin, pipeline, n_folds=5):
    """Cross-validation stratifiée multi-label.

    Pour multi-label, on stratifie sur la catégorie principale
    (première catégorie de chaque échantillon).
    """
    # Stratification sur la catégorie dominante
    primary_labels = y_bin.argmax(axis=1)

    skf = StratifiedKFold(n_splits=n_folds, shuffle=True, random_state=42)

    y_pred_all = np.zeros_like(y_bin)

    fold_f1s = []
    for fold, (train_idx, val_idx) in enumerate(skf.split(texts, primary_labels)):
        X_train = [texts[i] for i in train_idx]
        X_val = [texts[i] for i in val_idx]
        y_train = y_bin[train_idx]
        y_val = y_bin[val_idx]

        pipeline.fit(X_train, y_train)
        y_pred = pipeline.predict(X_val)

        fold_f1 = f1_score(y_val, y_pred, average="macro", zero_division=0)
        fold_f1s.append(fold_f1)
        y_pred_all[val_idx] = y_pred

        print(f"  Fold {fold + 1}: F1-macro = {fold_f1:.4f}")

    mean_f1 = np.mean(fold_f1s)
    std_f1 = np.std(fold_f1s)

    return y_pred_all, mean_f1, std_f1, fold_f1s


def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    synthetic_path = os.path.join(
        base_dir, "data", "nlp_training", "synthetic_data.json"
    )
    original_path = os.path.join(
        base_dir, "data", "nlp_training", "audit_training_data.json"
    )
    model_dir = os.path.join(base_dir, "models")

    do_cv = "--cv" in sys.argv

    # 1. Charger données
    print("=" * 60)
    print("Chargement des données...")
    print("=" * 60)
    texts, categories = load_all_data(synthetic_path, original_path)
    print(f"  Total échantillons: {len(texts)}")

    # 2. Binariser les labels
    pipeline, mlb = build_pipeline()
    y_bin = mlb.fit_transform(categories)

    # Distribution
    print("\nDistribution par catégorie:")
    for i, label in enumerate(LABELS):
        count = y_bin[:, i].sum()
        pct = count / len(texts) * 100
        print(f"  {label}: {int(count)} ({pct:.1f}%)")

    multi = sum(1 for row in y_bin if row.sum() > 1)
    print(f"  Multi-label: {multi} ({multi / len(texts) * 100:.1f}%)")

    if do_cv:
        # 3a. Cross-validation
        print("\n" + "=" * 60)
        print("Cross-validation (5 folds)")
        print("=" * 60)

        y_pred_cv, mean_f1, std_f1, fold_f1s = cross_validate(
            texts, y_bin, pipeline, n_folds=5
        )

        print(f"\n  F1-macro moyen: {mean_f1:.4f} (+/- {std_f1 * 2:.4f})")
        print(f"  Par fold: {[round(f, 4) for f in fold_f1s]}")

        print("\nRapport de classification (cross-validated):")
        print(
            classification_report(
                y_bin, y_pred_cv, target_names=LABELS, zero_division=0
            )
        )

    # 3b. Entraînement final sur toutes les données
    print("\n" + "=" * 60)
    print("Entraînement final (toutes les données)")
    print("=" * 60)

    pipeline.fit(texts, y_bin)

    # Évaluation sur les données d'entraînement (sanity check)
    y_pred_train = pipeline.predict(texts)
    train_f1 = f1_score(y_bin, y_pred_train, average="macro", zero_division=0)
    train_prec = precision_score(y_bin, y_pred_train, average="macro", zero_division=0)
    train_rec = recall_score(y_bin, y_pred_train, average="macro", zero_division=0)

    print(f"  F1-macro (train): {train_f1:.4f}")
    print(f"  Precision (train): {train_prec:.4f}")
    print(f"  Recall (train): {train_rec:.4f}")

    print("\nRapport de classification (train):")
    print(
        classification_report(y_bin, y_pred_train, target_names=LABELS, zero_division=0)
    )

    # 4. Sauvegarder le modèle
    os.makedirs(model_dir, exist_ok=True)

    pipeline_path = os.path.join(model_dir, "sklearn_classifier.pkl")
    mlb_path = os.path.join(model_dir, "sklearn_mlb.pkl")

    with open(pipeline_path, "wb") as f:
        pickle.dump(pipeline, f)
    with open(mlb_path, "wb") as f:
        pickle.dump(mlb, f)

    # Vérifier taille fichier
    size_kb = os.path.getsize(pipeline_path) / 1024
    print(f"\nModèle sauvegardé: {pipeline_path} ({size_kb:.0f} KB)")
    print(f"Labels sauvegardés: {mlb_path}")

    print("\n" + "=" * 60)
    print("Entraînement terminé avec succès!")
    print("=" * 60)


if __name__ == "__main__":
    main()
