"""Tests NLP Service."""
from app.services.nlp_service import nlp_service

def test_preprocess():
    """Test preprocessing."""
    text = "Machine CASSÉE !!! Besoin réparation 123"
    result = nlp_service.preprocess(text)
    
    assert result == "machine cassée besoin réparation"

def test_sentiment_negative():
    """Test sentiment négatif."""
    text = "Machine défaillante, problème grave, urgent"
    result = nlp_service.analyze_sentiment(text)
    
    assert result['sentiment'] == "Négatif"
    assert result['score'] < 0

def test_sentiment_positive():
    """Test sentiment positif."""
    text = "Excellente performance, machine fonctionne bien"
    result = nlp_service.analyze_sentiment(text)
    
    assert result['sentiment'] == "Positif"
    assert result['score'] > 0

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

def test_designation_dmi():
    """Test désignation DMI."""
    designation = nlp_service.suggest_designation("Négatif", ["Maintenance"])
    assert designation == "DMI"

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