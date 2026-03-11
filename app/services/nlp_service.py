"""Service NLP pour analyse commentaires d'audit.

Ce service analyse les commentaires textuels pour :
- Extraire les mots-clés (NER avec spaCy)
- Analyser le sentiment (TextBlob)
- Classifier le type de problème (5 catégories)
- Suggérer la désignation (AA/DMI/DMA)
- Suggérer le responsable selon la catégorie
"""

import spacy
from textblob import TextBlob
from typing import List, Dict, Optional
import re


class NLPService:
    """Service d'analyse NLP des commentaires d'audit."""

    def __init__(self):
        """Initialiser le modèle spaCy français."""
        try:
            self.nlp = spacy.load("fr_core_news_md")
            print("Modèle spaCy français chargé")
        except OSError:
            print("Modèle spaCy non trouvé. Installez avec:")
            print("  python -m spacy download fr_core_news_md")
            self.nlp = None

        # Keywords par catégorie de problème
        self.keywords_categories = {
            "Maintenance": [
                "panne",
                "défaillant",
                "défaillante",
                "cassé",
                "cassée",
                "usé",
                "usée",
                "réparer",
                "réparation",
                "machine",
                "équipement",
                "scanner",
                "câbles",
                "câble",
                "fil",
                "dysfonctionnement",
                "maintenance",
                "entretien",
                "huile",
                "graisse",
                "nettoyage",
                "calibration",
                "réglage",
            ],
            "Qualité": [
                "défaut",
                "défauts",
                "non-conforme",
                "non conforme",
                "qualité",
                "rebut",
                "contrôle",
                "inspection",
                "erreur",
                "erreurs",
                "précision",
                "mesure",
                "tolérance",
                "spécification",
            ],
            "Sécurité": [
                "danger",
                "dangereux",
                "risque",
                "risques",
                "accident",
                "sécurité",
                "HSE",
                "protection",
                "EPI",
                "casque",
                "gants",
                "zone dangereuse",
                "signalisation",
                "extincteur",
            ],
            "Formation": [
                "formation",
                "compétence",
                "compétences",
                "apprentissage",
                "procédure",
                "procédures",
                "méthode",
                "méthodes",
                "savoir-faire",
                "manuel",
                "instruction",
                "instructions",
                "expérience",
                "connaissance",
            ],
            "Organisation": [
                "process",
                "processus",
                "organisation",
                "collaboration",
                "communication",
                "réunion",
                "réunions",
                "coordination",
                "planning",
                "équipe",
                "service",
                "département",
            ],
        }

    def preprocess(self, text: str) -> str:
        """Nettoyer et normaliser le texte.

        Args:
            text: Texte brut à nettoyer

        Returns:
            Texte nettoyé en minuscules sans caractères spéciaux
        """
        if not text:
            return ""

        # Lowercase
        text = text.lower()

        # Supprimer caractères spéciaux (garder lettres françaises)
        text = re.sub(r"[^a-zàâäéèêëïîôöùûüç\s\-']", " ", text)

        # Supprimer espaces multiples
        text = re.sub(r"\s+", " ", text).strip()

        return text

    def extract_keywords(self, text: str) -> List[str]:
        """Extraire mots-clés pertinents avec spaCy.

        Args:
            text: Texte prétraité

        Returns:
            Liste de mots-clés (lemmes de noms et verbes)
        """
        if not self.nlp or not text:
            return []

        doc = self.nlp(text)

        keywords = []

        # Extraire noms et verbes importants (lemmatisés)
        for token in doc:
            if token.pos_ in ["NOUN", "VERB"] and not token.is_stop:
                keywords.append(token.lemma_)

        # Extraire entités nommées
        for ent in doc.ents:
            keywords.append(ent.text.lower())

        return list(set(keywords))

    def analyze_sentiment(self, text: str) -> Dict:
        """Analyser le sentiment du texte.

        Args:
            text: Texte à analyser

        Returns:
            Dict avec sentiment, score et confiance
            {
                "sentiment": "Positif|Neutre|Négatif",
                "score": float (-1 à 1),
                "confiance": float (0 à 1)
            }
        """
        try:
            blob = TextBlob(text)
            polarity = blob.sentiment.polarity  # -1 (négatif) à 1 (positif)

            # Classifier le sentiment
            if polarity > 0.1:
                sentiment = "Positif"
            elif polarity < -0.1:
                sentiment = "Négatif"
            else:
                sentiment = "Neutre"

            return {
                "sentiment": sentiment,
                "score": round(polarity, 2),
                "confiance": min(abs(polarity), 1.0),  # 0-1
            }

        except Exception as e:
            print(f"Erreur analyse sentiment: {e}")
            return {"sentiment": "Neutre", "score": 0.0, "confiance": 0.0}

    def classify_problem(self, text: str, keywords: List[str]) -> List[str]:
        """Classifier le type de problème.

        Analyse le texte et keywords pour identifier les catégories
        de problèmes présentes (multi-label possible).

        Args:
            text: Texte prétraité
            keywords: Mots-clés extraits

        Returns:
            Liste des catégories détectées (max 2)
            Ex: ["Maintenance", "Formation"]
        """
        text_lower = text.lower()
        categories = []

        for category, category_keywords in self.keywords_categories.items():
            # Compter le nombre de matches
            matches = sum(1 for kw in category_keywords if kw in text_lower)

            if matches > 0:
                # Calculer confiance (max 3 matches = 100%)
                confidence = min(matches / 3.0, 1.0)
                categories.append(
                    {"category": category, "matches": matches, "confidence": confidence}
                )

        # Trier par nombre de matches (plus pertinent d'abord)
        categories.sort(key=lambda x: x["matches"], reverse=True)

        # Retourner top 2 catégories (ou moins si < 2)
        return [c["category"] for c in categories[:2]]

    def suggest_designation(self, sentiment: str, categories: List[str]) -> str:
        """Suggérer le type de désignation (AA/DMI/DMA).

        Règles de décision :
        - Sécurité + Négatif → DMI (urgent)
        - Maintenance/Qualité → DMI (intervention)
        - Formation/Organisation → AA (amélioration)

        Args:
            sentiment: Sentiment détecté
            categories: Catégories de problèmes

        Returns:
            "AA" (Amélioration) ou "DMI" (Demande Intervention)
            ou "DMA" (Demande Approvisionnement)
        """
        # Règles simples de décision
        if sentiment == "Négatif" and "Sécurité" in categories:
            return "DMI"  # Problème sécurité urgent

        if "Maintenance" in categories or "Qualité" in categories:
            return "DMI"  # Nécessite intervention

        if "Formation" in categories or "Organisation" in categories:
            return "AA"  # Amélioration / optimisation

        # Par défaut
        return "AA"

    def suggest_responsable(self, categories: List[str]) -> str:
        """Suggérer le service responsable selon la catégorie.

        Args:
            categories: Liste des catégories détectées

        Returns:
            Nom du service responsable
        """
        # Mapping catégorie → responsable
        mapping = {
            "Maintenance": "Maintenance",
            "Qualité": "QM",
            "Sécurité": "HSE",
            "Formation": "RH",
            "Organisation": "Production",
        }

        # Prendre la première catégorie
        if categories:
            return mapping.get(categories[0], "Manager")

        return "Manager"

    def analyze(self, text: str) -> Optional[Dict]:
        """Analyse NLP complète d'un commentaire.

        Pipeline complet :
        1. Prétraitement du texte
        2. Extraction keywords (NER)
        3. Analyse sentiment
        4. Classification problème
        5. Suggestion désignation
        6. Suggestion responsable

        Args:
            text: Commentaire brut à analyser

        Returns:
            Dict avec tous les résultats ou None si texte trop court
            {
                "text_original": str,
                "text_clean": str,
                "keywords": List[str],
                "sentiment": Dict,
                "categories": List[str],
                "designation": str,
                "responsable": str
            }
        """
        # Validation : texte minimum 10 caractères
        if not text or len(text.strip()) < 10:
            return None

        try:
            # 1. Preprocessing
            clean_text = self.preprocess(text)

            # 2. Extraction keywords
            keywords = self.extract_keywords(clean_text)

            # 3. Analyse sentiment
            sentiment_result = self.analyze_sentiment(clean_text)

            # 4. Classification problème
            categories = self.classify_problem(clean_text, keywords)

            # 5. Suggestion désignation
            designation = self.suggest_designation(
                sentiment_result["sentiment"], categories
            )

            # 6. Suggestion responsable
            responsable = self.suggest_responsable(categories)

            return {
                "text_original": text,
                "text_clean": clean_text,
                "keywords": keywords,
                "sentiment": sentiment_result,
                "categories": categories,
                "designation": designation,
                "responsable": responsable,
            }

        except Exception as e:
            print(f"Erreur analyse NLP: {e}")
            return None


# Instance globale singleton
nlp_service = NLPService()