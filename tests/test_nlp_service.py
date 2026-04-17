"""Tests NLP Service."""

from app.services.nlp_service import nlp_service


def test_preprocess():
    """Test preprocessing."""
    text = "Machine CASSÉE !!! Besoin réparation 123"
    result = nlp_service.preprocess(text)

    assert result == "machine cassée besoin réparation"


def test_extract_keywords():
    """Test extraction de mots-clés avec lemmatisation."""
    text = "scanner défaillant câbles usés besoin réparation"
    keywords = nlp_service.extract_keywords(text)

    assert isinstance(keywords, list)
    assert len(keywords) > 0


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
    """Test classification sécurité."""
    text = "Zone dangereuse, risque accident, EPI manquants"
    keywords = nlp_service.extract_keywords(text)
    categories = nlp_service.classify_problem(text, keywords)

    assert "Sécurité" in categories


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

    categories, _, ml_used = nlp_service._ensemble_categories(rule_categories, ml_result)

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
