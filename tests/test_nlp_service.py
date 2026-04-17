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
    assert 0 <= result["confiance"] <= 1


def test_analyze_short_text():
    """Test texte trop court."""
    result = nlp_service.analyze("Court")
    assert result is None


def test_analyze_empty_text():
    """Test texte vide."""
    result = nlp_service.analyze("")
    assert result is None
