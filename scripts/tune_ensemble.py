"""Tuning du seuil sklearn et des poids de l'ensemble.

Teste toutes les combinaisons de:
- Seuil sklearn: 0.3 à 0.7
- Poids ensemble rule-based: 0.2 à 0.6
pour trouver le F1-macro optimal.
"""

import json, os, sys, numpy as np
from sklearn.metrics import f1_score

LABELS = ["Maintenance", "Qualité", "Sécurité", "Formation", "Organisation"]
CAT_TO_ID = {label: i for i, label in enumerate(LABELS)}


def load_all_data():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    syn_path = os.path.join(base_dir, "data", "nlp_training", "synthetic_data.json")
    orig_path = os.path.join(
        base_dir, "data", "nlp_training", "audit_training_data.json"
    )

    texts, true_labels = [], []

    if os.path.exists(syn_path):
        with open(syn_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for s in data["samples"]:
            texts.append(s["text"])
            vec = [0] * 5
            for cat in s["categories"]:
                if cat in CAT_TO_ID:
                    vec[CAT_TO_ID[cat]] = 1
            true_labels.append(vec)

    if os.path.exists(orig_path):
        with open(orig_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for s in data["samples"]:
            texts.append(s["audit_point"])
            vec = [0] * 5
            for cat in s["categories"]:
                if cat in CAT_TO_ID:
                    vec[CAT_TO_ID[cat]] = 1
            true_labels.append(vec)

    return texts, np.array(true_labels)


def cats_to_vec(cats):
    vec = [0] * 5
    for c in cats:
        if c in CAT_TO_ID:
            vec[CAT_TO_ID[c]] = 1
    return vec


def get_rule_based_predictions(texts):
    from app.services.nlp_service import NLPService

    service = NLPService()
    results = []
    for text in texts:
        clean = service.preprocess(text)
        kw = service.extract_keywords(clean)
        cats = service.classify_problem(clean, kw)
        results.append(cats)
    return results


def get_sklearn_raw_scores(texts):
    """Get raw sigmoid scores from sklearn for each text."""
    import pickle

    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    pipeline_path = os.path.join(base_dir, "models", "sklearn_classifier.pkl")
    mlb_path = os.path.join(base_dir, "models", "sklearn_mlb.pkl")

    with open(pipeline_path, "rb") as f:
        pipeline = pickle.load(f)
    with open(mlb_path, "rb") as f:
        mlb = pickle.load(f)

    all_scores = []
    for text in texts:
        raw = pipeline.decision_function([text])[0]
        probas = 1 / (1 + np.exp(-raw))
        all_scores.append(
            {mlb.classes_[i]: float(probas[i]) for i in range(len(mlb.classes_))}
        )
    return all_scores


def ensemble_predict(rule_cats, sk_scores, sk_threshold, rb_weight, sk_weight):
    """Predict categories with given parameters."""
    category_scores = {}

    # Rule-based votes
    for i, cat in enumerate(rule_cats):
        w = rb_weight * (1.0 if i == 0 else 0.7)
        category_scores[cat] = category_scores.get(cat, 0) + w

    # Sklearn votes (filtered by threshold)
    for cat, prob in sk_scores.items():
        if prob >= sk_threshold:
            category_scores[cat] = category_scores.get(cat, 0) + sk_weight * prob

    # Agreement bonus
    sk_cats = [c for c, p in sk_scores.items() if p >= sk_threshold]
    for cat in rule_cats:
        if cat in sk_cats:
            category_scores[cat] += 0.1

    sorted_cats = sorted(category_scores.items(), key=lambda x: x[1], reverse=True)
    return [c for c, _ in sorted_cats[:2] if _ > 0]


def main():
    print("Loading data...")
    texts, y_true = load_all_data()
    print(f"Samples: {len(texts)}")

    print("Computing rule-based predictions...")
    rb_preds = get_rule_based_predictions(texts)

    print("Computing sklearn raw scores...")
    sk_scores = get_sklearn_raw_scores(texts)

    print("\nGrid search: threshold x weights")
    print("-" * 70)

    best_f1 = 0
    best_params = {}

    for sk_thresh in [0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70]:
        for rb_w in [0.20, 0.30, 0.40, 0.50, 0.60]:
            sk_w = 1.0 - rb_w

            y_pred = []
            for i in range(len(texts)):
                cats = ensemble_predict(
                    rb_preds[i], sk_scores[i], sk_thresh, rb_w, sk_w
                )
                y_pred.append(cats_to_vec(cats))
            y_pred = np.array(y_pred)

            f1 = f1_score(y_true, y_pred, average="macro", zero_division=0)

            if f1 > best_f1:
                best_f1 = f1
                best_params = {
                    "sk_threshold": sk_thresh,
                    "rb_weight": rb_w,
                    "sk_weight": sk_w,
                }
                print(
                    f"  NEW BEST: F1={f1:.4f}  threshold={sk_thresh}  rb_w={rb_w}  sk_w={sk_w}"
                )

    print("\n" + "=" * 60)
    print(f"BEST F1-macro: {best_f1:.4f}")
    print(f"BEST PARAMS: {best_params}")
    print("=" * 60)

    # Final detailed report with best params
    from sklearn.metrics import classification_report

    y_pred_final = []
    for i in range(len(texts)):
        cats = ensemble_predict(
            rb_preds[i],
            sk_scores[i],
            best_params["sk_threshold"],
            best_params["rb_weight"],
            best_params["sk_weight"],
        )
        y_pred_final.append(cats_to_vec(cats))
    y_pred_final = np.array(y_pred_final)

    print("\nDetailed report with best params:")
    print(
        classification_report(
            y_true, y_pred_final, target_names=LABELS, zero_division=0
        )
    )


if __name__ == "__main__":
    main()
