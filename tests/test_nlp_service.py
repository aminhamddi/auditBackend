"""Tests NLP Service."""

from app.services.nlp_service import nlp_service


def test_preprocess():
    """Test preprocessing."""
    text = "Machine CASSÉE !!! Besoin réparation 123"
    result = nlp_service.preprocess(text)

    assert result == "machine cassée besoin réparation"


def test_extract_keywords():
    """Test extraction de mots-cles avec ou sans spaCy."""
    text = "scanner défaillant câbles usés besoin réparation"
    keywords = nlp_service.extract_keywords(text)

    assert isinstance(keywords, list)
    assert isinstance(keywords[0] if keywords else "", str)


def test_sentiment_negative():
    """Test sentiment négatif."""
    text = "Machine défaillante, problème grave, urgent, panne"
    result = nlp_service.analyze_sentiment(text)

    assert result["sentiment"] == "Négatif"
    assert result["score"] < 0


def test_sentiment_positive():
    """Test sentiment positif."""
    text = "Excellente performance, machine fonctionne bien, bon travail"
    result = nlp_service.analyze_sentiment(text)

    assert result["sentiment"] == "Positif"
    assert result["score"] > 0


def test_sentiment_neutral():
    """Test sentiment neutre."""
    text = "La machine est dans la zone de production numéro 3"
    result = nlp_service.analyze_sentiment(text)

    assert result["sentiment"] == "Neutre"


def test_classification_maintenance():
    """Test classification maintenance."""
    text = "Scanner défaillant, câbles usés, besoin réparation"
    keywords = nlp_service.extract_keywords(text)
    categories = nlp_service.classify_problem(text, keywords)

    assert "Maintenance" in categories


def test_classification_formation():
    """Test classification formation."""
    text = "Besoin formation opérateurs, procédure mal comprise"
    keywords = nlp_service.extract_keywords(text)
    categories = nlp_service.classify_problem(text, keywords)

    assert "Formation" in categories


def test_classification_securite():
    """Test classification securite (sans accents)."""
    text = "Zone dangereuse, risque accident, EPI manquants"
    keywords = nlp_service.extract_keywords(text)
    categories = nlp_service.classify_problem(text, keywords)

    assert "Securite" in categories


def test_designation_dmi():
    """Test désignation DMI."""
    designation = nlp_service.suggest_designation("Négatif", ["Maintenance"])
    assert designation == "DMI"


def test_designation_aa():
    """Test désignation AA."""
    designation = nlp_service.suggest_designation("Neutre", ["Formation"])
    assert designation == "AA"


def test_calculate_confidence():
    """Test calcul confiance dynamique."""
    categories = [{"category": "Maintenance"}]
    sentiment_result = {"score": -0.5, "confiance": 0.7}
    keywords = ["scanner", "câbles", "réparation"]

    confidence = nlp_service.calculate_confidence(
        categories, sentiment_result, keywords
    )

    assert 0 <= confidence <= 1
    assert confidence > 0


def test_analyze_complete():
    """Test analyse complète."""
    text = "Machine scanner défaillante, câbles usés, formation nécessaire"
    result = nlp_service.analyze(text)

    assert result is not None
    assert "keywords" in result
    assert "sentiment" in result
    assert "categories" in result
    assert "designation" in result
    assert "responsable" in result
    assert "confiance" in result
    assert "ml_used" in result
    assert 0 <= result["confiance"] <= 1


def test_analyze_short_text():
    """Test texte trop court."""
    result = nlp_service.analyze("Court")
    assert result is None


def test_analyze_empty_text():
    """Test texte vide."""
    result = nlp_service.analyze("")
    assert result is None


def test_ensemble_applies_ml_threshold():
    """Le vote ML ne doit compter que pour les scores >= seuil configuré."""
    rule_categories = ["Maintenance"]
    ml_result = {
        "all_confiances": {"Maintenance": 0.50, "Qualité": 0.90},
        "confiance": 0.90,
    }

    categories, _, ml_used = nlp_service._ensemble_categories(
        rule_categories, ml_result
    )

    assert ml_used is True
    assert "Qualité" in categories


def test_ensemble_fallback_to_rule_when_no_ml_vote():
    """Si aucun score ML ne passe le seuil, fallback rule-based."""
    rule_categories = ["Formation"]
    ml_result = {
        "all_confiances": {
            "Maintenance": 0.30,
            "Qualité": 0.32,
            "Sécurité": 0.40,
            "Formation": 0.41,
            "Organisation": 0.35,
        },
        "confiance": 0.41,
    }

    categories, _, _ = nlp_service._ensemble_categories(rule_categories, ml_result)

    assert categories[0] == "Formation"


def test_ensemble_vote_composition():
    """Les votes rule-based et ML doivent etre composes correctement."""
    rule_categories = ["Maintenance", "Formation"]
    ml_result = {
        "all_confiances": {"Maintenance": 0.90, "Qualité": 0.85},
        "confiance": 0.90,
    }

    categories, confidence, ml_used = nlp_service._ensemble_categories(
        rule_categories, ml_result
    )

    assert ml_used is True
    assert "Maintenance" in categories
    assert "Formation" in categories or "Qualité" in categories


def test_ensemble_agreement_bonus():
    """Quand rule et ML concordent, le bonus doit etre applique."""
    rule_categories = ["Maintenance"]
    ml_result = {
        "all_confiances": {"Maintenance": 0.90, "Sécurité": 0.50},
        "confiance": 0.90,
    }

    categories, confidence, ml_used = nlp_service._ensemble_categories(
        rule_categories, ml_result
    )

    assert "Maintenance" in categories
    assert confidence > nlp_service.rule_weight * 1.0


def test_ensemble_agreement_bonus_only_for_matching():
    """Le bonus ne s'applique qu'aux categories en accord (ML above threshold)."""
    rule_categories = ["Formation"]
    ml_result = {
        "all_confiances": {"Maintenance": 0.90, "Formation": 0.70},
        "confiance": 0.90,
    }

    categories, _, _ = nlp_service._ensemble_categories(rule_categories, ml_result)

    assert "Formation" in categories
    assert "Maintenance" in categories


def test_ensemble_top_k_limited():
    """Le resultat doit etre limite a max_categories."""
    rule_categories = ["Maintenance", "Formation", "Organisation"]
    ml_result = {
        "all_confiances": {
            "Maintenance": 0.90,
            "Formation": 0.85,
            "Organisation": 0.80,
            "Qualité": 0.75,
            "Sécurité": 0.70,
        },
        "confiance": 0.90,
    }

    categories, _, _ = nlp_service._ensemble_categories(rule_categories, ml_result)

    assert len(categories) <= nlp_service.max_categories


def test_ensemble_deterministic_output():
    """Les memes entrees doivent produire le meme resultat (tri stable)."""
    rule_categories = ["Formation", "Maintenance"]
    ml_result = {
        "all_confiances": {
            "Maintenance": 0.90,
            "Formation": 0.85,
            "Organisation": 0.80,
        },
        "confiance": 0.90,
    }

    cats1, conf1, ml1 = nlp_service._ensemble_categories(rule_categories, ml_result)
    cats2, conf2, ml2 = nlp_service._ensemble_categories(rule_categories, ml_result)

    assert cats1 == cats2
    assert conf1 == conf2
    assert ml1 == ml2


def test_ensemble_sklearn_threshold_explicit():
    """Les votes ML doivent respecter le seuil sklearn (0.55)."""
    rule_categories = ["Formation"]
    ml_result = {
        "all_confiances": {
            "Formation": 0.50,
            "Maintenance": 0.70,
        },
        "confiance": 0.70,
    }

    categories, _, _ = nlp_service._ensemble_categories(rule_categories, ml_result)

    assert "Formation" not in categories
    assert "Maintenance" in categories


def test_ensemble_empty_ml_result():
    """Si ML non disponible, fallback vers rule-based."""
    rule_categories = ["Sécurité", "Maintenance"]

    categories, confidence, ml_used = nlp_service._ensemble_categories(
        rule_categories, None
    )

    assert ml_used is False
    assert categories == rule_categories
    assert confidence == 0.0


def test_ensemble_fallback_when_no_category_above_threshold():
    """Si aucune categorie ne depasse le seuil, prendre le meilleur score."""
    rule_categories = ["Organisation"]
    ml_result = {
        "all_confiances": {
            "Formation": 0.10,
            "Maintenance": 0.15,
        },
        "confiance": 0.15,
    }

    categories, _, _ = nlp_service._ensemble_categories(rule_categories, ml_result)

    assert len(categories) >= 1
