"""Script d'entraînement du classifieur XGBoost pour la classification NLP.

Ce script entraîne un classifieur XGBoost sur les données augmentées
pour classifier les commentaires d'audit en 5 catégories.

Pipeline:
1. Charger les données augmentées
2. Prétraiter le texte (TF-IDF)
3. Entraîner XGBoost multi-label
4. Évaluer avec cross-validation
5. Sauvegarder le modèle
"""

import json
import os
import pickle
from typing import List, Dict, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import cross_val_score
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.metrics import classification_report
from sklearn.multiclass import OneVsRestClassifier
import xgboost as xgb


def load_augmented_data(data_path: str) -> Tuple[List[str], List[List[str]]]:
    """Charger les données augmentées.

    Args:
        data_path: Chemin vers le fichier JSON augmenté

    Returns:
        Tuple (texts, categories) où texts est une liste de textes
        et categories est une liste de listes de catégories
    """
    with open(data_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    samples = data["samples"]

    # Combiner audit_point et corrective_action pour plus de contexte
    texts = []
    categories = []

    for sample in samples:
        text = f"{sample['audit_point']} {sample['corrective_action']}"
        texts.append(text)
        categories.append(sample["categories"])

    return texts, categories


def preprocess_text(text: str) -> str:
    """Prétraiter le texte pour le classifieur.

    Args:
        text: Texte brut

    Returns:
        Texte nettoyé
    """
    import re

    # Lowercase
    text = text.lower()

    # Supprimer caractères spéciaux (garder lettres françaises)
    text = re.sub(r"[^a-zàâäéèêëïîôöùûüç\s]", " ", text)

    # Supprimer espaces multiples
    text = re.sub(r"\s+", " ", text).strip()

    return text


def train_classifier(
    texts: List[str],
    categories: List[List[str]],
    model_output_path: str,
    vectorizer_output_path: str,
    mlb_output_path: str,
):
    """Entraîner le classifieur XGBoost.

    Args:
        texts: Liste des textes
        categories: Liste des catégories (multi-label)
        model_output_path: Chemin pour sauvegarder le modèle
        vectorizer_output_path: Chemin pour sauvegarder le vectoriseur
        mlb_output_path: Chemin pour sauvegarder le MultiLabelBinarizer
    """
    print(f"Nombre d'échantillons: {len(texts)}")

    # Prétraiter les textes
    preprocessed_texts = [preprocess_text(t) for t in texts]

    # Vectorisation TF-IDF
    print("Vectorisation TF-IDF...")
    vectorizer = TfidfVectorizer(
        max_features=5000,
        ngram_range=(1, 2),  # Unigrams et bigrams
        min_df=1,
        max_df=0.95,
        sublinear_tf=True,
    )
    X = vectorizer.fit_transform(preprocessed_texts)
    print(f"Dimensionnalité TF-IDF: {X.shape}")

    # Encodage multi-label des catégories
    mlb = MultiLabelBinarizer()
    y = mlb.fit_transform(categories)
    print(f"Catégories: {mlb.classes_}")
    print(f"Distribution par catégorie: {y.sum(axis=0)}")

    # Entraîner XGBoost avec OneVsRest pour multi-label
    print("\nEntraînement XGBoost...")

    # Classifieur de base XGBoost
    base_classifier = xgb.XGBClassifier(
        n_estimators=100,
        max_depth=6,
        learning_rate=0.1,
        objective="binary:logistic",
        eval_metric="logloss",
        use_label_encoder=False,
        random_state=42,
    )

    # OneVsRest pour multi-label
    classifier = OneVsRestClassifier(base_classifier)
    classifier.fit(X, y)

    # Évaluation avec cross-validation
    print("\nÉvaluation avec cross-validation (5 folds)...")
    cv_scores = cross_val_score(
        OneVsRestClassifier(
            xgb.XGBClassifier(
                n_estimators=100,
                max_depth=6,
                learning_rate=0.1,
                use_label_encoder=False,
                random_state=42,
            )
        ),
        X,
        y,
        cv=min(5, len(set(tuple(c) for c in categories))),
        scoring="f1_macro",
    )
    print(
        f"F1-score (cross-validation): {cv_scores.mean():.3f} (+/- {cv_scores.std() * 2:.3f})"
    )

    # Rapport de classification sur toutes les données
    print("\nRapport de classification (training set):")
    y_pred = classifier.predict(X)
    print(classification_report(y, y_pred, target_names=mlb.classes_))

    # Sauvegarder le modèle
    os.makedirs(os.path.dirname(model_output_path), exist_ok=True)

    with open(model_output_path, "wb") as f:
        pickle.dump(classifier, f)
    print(f"Modèle sauvegardé: {model_output_path}")

    with open(vectorizer_output_path, "wb") as f:
        pickle.dump(vectorizer, f)
    print(f"Vectoriseur sauvegardé: {vectorizer_output_path}")

    with open(mlb_output_path, "wb") as f:
        pickle.dump(mlb, f)
    print(f"MultiLabelBinarizer sauvegardé: {mlb_output_path}")

    return classifier, vectorizer, mlb


def predict_sample(
    text: str,
    classifier,
    vectorizer,
    mlb,
    threshold: float = 0.5,
) -> Dict:
    """Prédire les catégories d'un texte.

    Args:
        text: Texte à classifier
        classifier: Modèle XGBoost entraîné
        vectorizer: Vectoriseur TF-IDF
        mlb: MultiLabelBinarizer
        threshold: Seuil de confiance

    Returns:
        Dict avec catégories et scores de confiance
    """
    preprocessed = preprocess_text(text)
    X = vectorizer.transform([preprocessed])

    # Prédire les probabilités
    probas = classifier.predict_proba(X)[0]

    # Filtrer par seuil
    categories = []
    confidences = {}
    for i, prob in enumerate(probas):
        if prob >= threshold:
            cat = mlb.classes_[i]
            categories.append(cat)
            confidences[cat] = round(float(prob), 3)

    return {
        "categories": categories,
        "confiances": confidences,
        "all_probas": {
            mlb.classes_[i]: round(float(p), 3) for i, p in enumerate(probas)
        },
    }


if __name__ == "__main__":
    data_path = "data/nlp_training/augmented_data.json"
    model_dir = "models"

    model_path = os.path.join(model_dir, "xgboost_classifier.pkl")
    vectorizer_path = os.path.join(model_dir, "tfidf_vectorizer.pkl")
    mlb_path = os.path.join(model_dir, "mlb.pkl")

    # Vérifier que les données augmentées existent
    if not os.path.exists(data_path):
        print(f"Données augmentées non trouvées: {data_path}")
        print("Exécutez d'abord: python scripts/augment_training_data.py")
        exit(1)

    # Charger les données
    texts, categories = load_augmented_data(data_path)

    # Entraîner le modèle
    classifier, vectorizer, mlb = train_classifier(
        texts, categories, model_path, vectorizer_path, mlb_path
    )

    # Test de prédiction
    print("\n" + "=" * 60)
    print("Test de prédiction:")
    print("=" * 60)

    test_samples = [
        "Machine scanner défaillante, besoin réparation urgente",
        "Formation nécessaire sur les codes d'arrêt pour les opérateurs",
        "Réunion journalière ne se tient pas régulièrement",
        "Stock non fiable, écarts détectés lors de l'inventaire",
        "EPI manquants dans la zone de découpage",
    ]

    for text in test_samples:
        result = predict_sample(text, classifier, vectorizer, mlb)
        print(f"\nTexte: {text}")
        print(f"Catégories: {result['categories']}")
        print(f"Confiance: {result['confiances']}")
