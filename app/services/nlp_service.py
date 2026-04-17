"""Service NLP pour analyse commentaires d'audit.

Ce service analyse les commentaires textuels pour :
- Extraire les mots-clés (spaCy lemmatization + PhraseMatcher)
- Analyser le sentiment (transformer multilingual BERT)
- Classifier le type de problème (5 catégories)
- Suggérer la désignation (AA/DMI/DMA)
- Suggérer le responsable selon la catégorie

Pipeline : Rule-based (weighted scoring) avec détection de négation,
matching accent-insensible et scoring par proximité.
"""

import unicodedata

import spacy
from spacy.matcher import PhraseMatcher
from typing import List, Dict, Optional, Tuple
import re
from app.config import settings

# Flag de disponibilité du modèle transformer français
NLP_AVAILABLE = False
sentiment_pipeline = None


def _load_sentiment_model():
    """Charger le modèle de sentiment français."""
    global NLP_AVAILABLE, sentiment_pipeline
    try:
        from transformers import pipeline

        sentiment_pipeline = pipeline(
            "sentiment-analysis",
            model="nlptown/bert-base-multilingual-uncased-sentiment",
            top_k=None,
        )
        NLP_AVAILABLE = True
    except Exception:
        NLP_AVAILABLE = False
        sentiment_pipeline = None


# Chargement différé du modèle de sentiment
def get_sentiment_pipeline():
    """Récupérer ou charger le modèle de sentiment."""
    global NLP_AVAILABLE, sentiment_pipeline
    if sentiment_pipeline is None:
        _load_sentiment_model()
    return sentiment_pipeline


def remove_accents(text: str) -> str:
    """Supprimer les accents d'une chaîne pour la comparaison.

    Args:
        text: Texte avec accents

    Returns:
        Texte sans accents
    """
    nfkd_form = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd_form if not unicodedata.combining(c))


class NLPService:
    """Service d'analyse NLP des commentaires d'audit."""

    def __init__(self):
        """Initialiser le modèle spaCy français et PhraseMatcher."""
        try:
            self.nlp = spacy.load("fr_core_news_md")
        except OSError:
            self.nlp = None

        # Configuration de l'ensemble hybride (centralisée)
        self.sk_threshold = settings.NLP_SK_THRESHOLD
        self.rule_weight = settings.NLP_RULE_WEIGHT
        self.ml_weight = settings.NLP_ML_WEIGHT
        self.agreement_bonus = settings.NLP_AGREEMENT_BONUS
        self.max_categories = settings.NLP_MAX_CATEGORIES

        # Mots de négation
        self.negation_words = {
            "pas",
            "pas de",
            "pas d'",
            "aucun",
            "aucune",
            "sans",
            "manque",
            "manque de",
            "ne pas",
            "n'est pas",
            "ne sont pas",
            "ne fonctionne pas",
            "jamais",
            "plus",
            "plus de",
            "nullement",
        }

        # Maps normalized (accent-free) to (category, weight) for production-style comments
        # Higher weight = more specific domain term
        self.keyword_weights = {
            # ===== Maintenance (specific terms) =====
            "panne": ("Maintenance", 3),
            "defaillant": ("Maintenance", 3),
            "defaillante": ("Maintenance", 3),
            "casse": ("Maintenance", 3),
            "cassee": ("Maintenance", 3),
            "use": ("Maintenance", 2),
            "usee": ("Maintenance", 2),
            "reparer": ("Maintenance", 2),
            "reparation": ("Maintenance", 2),
            "dysfonctionnement": ("Maintenance", 3),
            "fuite": ("Maintenance", 3),
            "fuite d'huile": ("Maintenance", 4),
            "fuite huile": ("Maintenance", 4),
            "bruit anormal": ("Maintenance", 4),
            "bruit bizarre": ("Maintenance", 4),
            "vibration": ("Maintenance", 2),
            "surchauffe": ("Maintenance", 3),
            "hors service": ("Maintenance", 4),
            "en panne": ("Maintenance", 4),
            "arret technique": ("Maintenance", 3),
            "bon de travail": ("Maintenance", 3),
            "5s": ("Maintenance", 3),
            "ltpm": ("Maintenance", 4),
            "mtbf": ("Maintenance", 4),
            "preventive": ("Maintenance", 3),
            "maintenance": ("Maintenance", 2),
            "entretien": ("Maintenance", 2),
            "huile": ("Maintenance", 2),
            "graisse": ("Maintenance", 2),
            "nettoyage": ("Maintenance", 2),
            "calibration": ("Maintenance", 3),
            "reglage": ("Maintenance", 2),
            "electrique": ("Maintenance", 2),
            "mecanique": ("Maintenance", 2),
            "pneumatique": ("Maintenance", 3),
            "hydraulique": ("Maintenance", 3),
            "moteur": ("Maintenance", 2),
            "courroie": ("Maintenance", 3),
            "roulement": ("Maintenance", 3),
            "consommation": ("Maintenance", 2),
            "coupe": ("Maintenance", 1),
            "table": ("Maintenance", 1),
            "outil": ("Maintenance", 1),
            "traction": ("Maintenance", 2),
            "micrometre": ("Maintenance", 3),
            "regle": ("Maintenance", 1),
            "pivotement": ("Maintenance", 3),
            "terrage": ("Maintenance", 3),
            "vitesse": ("Maintenance", 1),
            "parametres": ("Maintenance", 1),
            "instruction 3406": ("Maintenance", 4),
            "instruction 3407": ("Maintenance", 4),
            "kits": ("Maintenance", 2),
            "joints": ("Maintenance", 2),
            "scanner": ("Maintenance", 1),
            "cables": ("Maintenance", 2),
            "cable": ("Maintenance", 2),
            "machine": ("Maintenance", 1),
            "equipement": ("Maintenance", 1),
            "piece": ("Maintenance", 1),
            "defectueux": ("Maintenance", 3),
            "defectueuse": ("Maintenance", 3),
            "decoupage": ("Maintenance", 1),
            "presse": ("Maintenance", 1),
            # ===== Qualité =====
            "defaut": ("Qualite", 3),
            "defauts": ("Qualite", 3),
            "non-conforme": ("Qualite", 4),
            "non conforme": ("Qualite", 4),
            "qualite": ("Qualite", 1),
            "rebut": ("Qualite", 3),
            "taux de rebut": ("Qualite", 4),
            "controle": ("Qualite", 2),
            "inspection": ("Qualite", 2),
            "erreur": ("Qualite", 3),
            "erreurs": ("Qualite", 3),
            "precision": ("Qualite", 2),
            "mesure": ("Qualite", 1),
            "tolerance": ("Qualite", 3),
            "hors tolerance": ("Qualite", 4),
            "specification": ("Qualite", 2),
            "conformite": ("Qualite", 2),
            "norme": ("Qualite", 2),
            "standard": ("Qualite", 1),
            "deviation": ("Qualite", 3),
            "ecart": ("Qualite", 2),
            "variation": ("Qualite", 2),
            "mauvaise qualite": ("Qualite", 4),
            "produit defectueux": ("Qualite", 4),
            "taux de rejet": ("Qualite", 4),
            "cao": ("Qualite", 3),
            "oee": ("Qualite", 1),
            "concordance": ("Qualite", 3),
            "donnees": ("Qualite", 1),
            "base": ("Qualite", 1),
            "access": ("Qualite", 3),
            "power bi": ("Qualite", 3),
            "reporting": ("Qualite", 2),
            "indicateurs": ("Qualite", 1),
            "stock": ("Qualite", 1),
            "fiabilite": ("Qualite", 3),
            "inventaire": ("Qualite", 2),
            "inventaire tournant": ("Qualite", 4),
            "non enregistre": ("Qualite", 4),
            "not stored": ("Qualite", 4),
            "hors systeme": ("Qualite", 4),
            "date cible": ("Qualite", 4),
            "target": ("Qualite", 2),
            "wi3366": ("Qualite", 3),
            "formulaire": ("Qualite", 1),
            "coherence": ("Qualite", 2),
            "ecarts": ("Qualite", 3),
            "cartes": ("Qualite", 1),
            "demande client": ("Qualite", 3),
            "pagode": ("Qualite", 2),
            # ===== Sécurité =====
            "danger": ("Securite", 4),
            "dangereux": ("Securite", 4),
            "risque": ("Securite", 3),
            "risques": ("Securite", 3),
            "accident": ("Securite", 4),
            "securite": ("Securite", 2),
            "hse": ("Securite", 3),
            "protection": ("Securite", 2),
            "epi": ("Securite", 4),
            "casque": ("Securite", 2),
            "gants": ("Securite", 2),
            "zone dangereuse": ("Securite", 4),
            "signalisation": ("Securite", 3),
            "extincteur": ("Securite", 3),
            "incident": ("Securite", 3),
            "blessure": ("Securite", 4),
            "chute": ("Securite", 3),
            "glissade": ("Securite", 3),
            "choc electrique": ("Securite", 4),
            "incendie": ("Securite", 4),
            "fuite gaz": ("Securite", 4),
            "prevention": ("Securite", 2),
            "equipement protection": ("Securite", 4),
            "consigne securite": ("Securite", 4),
            "non conforme securite": ("Securite", 4),
            "anomalie securite": ("Securite", 4),
            "protections": ("Securite", 3),
            "lunettes": ("Securite", 2),
            "chaussures": ("Securite", 2),
            # ===== Formation =====
            "formation": ("Formation", 2),
            "competence": ("Formation", 2),
            "competences": ("Formation", 2),
            "apprentissage": ("Formation", 2),
            "procedure": ("Formation", 1),
            "procedures": ("Formation", 1),
            "methode": ("Formation", 1),
            "methodes": ("Formation", 1),
            "savoir-faire": ("Formation", 2),
            "manuel": ("Formation", 1),
            "instruction": ("Formation", 1),
            "instructions": ("Formation", 1),
            "experience": ("Formation", 2),
            "connaissance": ("Formation", 2),
            "incompetent": ("Formation", 3),
            "mal forme": ("Formation", 3),
            "besoin formation": ("Formation", 4),
            "defaut formation": ("Formation", 4),
            "manque formation": ("Formation", 4),
            "operateur inexpérimente": ("Formation", 4),
            "nouveau": ("Formation", 1),
            "debutant": ("Formation", 2),
            "accompagnement": ("Formation", 2),
            "tutorat": ("Formation", 2),
            "mentorat": ("Formation", 2),
            "recyclage": ("Formation", 3),
            "cadu": ("Formation", 3),
            "requalification": ("Formation", 3),
            "opex": ("Formation", 3),
            "examen": ("Formation", 2),
            "test": ("Formation", 1),
            "certification": ("Formation", 2),
            "simulation": ("Formation", 2),
            "objectif oee": ("Formation", 3),
            "resultat oee": ("Formation", 3),
            "oee live": ("Formation", 3),
            "oee-j1-g4": ("Formation", 3),
            "calcul": ("Formation", 1),
            "desactivation": ("Formation", 2),
            "shift": ("Formation", 1),
            "mise en rebut": ("Formation", 2),
            "transfert": ("Formation", 1),
            "instruction 3323": ("Formation", 4),
            "codes d'arret": ("Formation", 4),
            "codes arret": ("Formation", 4),
            "saisie": ("Formation", 1),
            "operateur": ("Formation", 1),
            "operateurs": ("Formation", 1),
            "former": ("Formation", 2),
            "apprendre": ("Formation", 2),
            "savoir": ("Formation", 1),
            # ===== Organisation =====
            "process": ("Organisation", 2),
            "processus": ("Organisation", 2),
            "organisation": ("Organisation", 2),
            "collaboration": ("Organisation", 2),
            "communication": ("Organisation", 2),
            "reunion": ("Organisation", 2),
            "reunions": ("Organisation", 2),
            "coordination": ("Organisation", 2),
            "planning": ("Organisation", 2),
            "equipe": ("Organisation", 1),
            "service": ("Organisation", 1),
            "departement": ("Organisation", 1),
            "gestion": ("Organisation", 1),
            "management": ("Organisation", 2),
            "supervision": ("Organisation", 2),
            "chef": ("Organisation", 1),
            "responsable": ("Organisation", 1),
            "manque coordination": ("Organisation", 4),
            "mauvaise organisation": ("Organisation", 4),
            "délai": ("Organisation", 2),
            "retard": ("Organisation", 3),
            "deadline": ("Organisation", 2),
            "priorite": ("Organisation", 2),
            "journaliere": ("Organisation", 2),
            "journalière": ("Organisation", 2),
            "prenantes": ("Organisation", 1),
            "quotidien": ("Organisation", 2),
            "suivi": ("Organisation", 2),
            "actions correctives": ("Organisation", 3),
            "partage": ("Organisation", 2),
            "interpretation": ("Organisation", 2),
            "pdca": ("Organisation", 3),
            "oee-wsd": ("Organisation", 3),
            "cycle": ("Organisation", 1),
            "chantiers": ("Organisation", 2),
            "amelioration": ("Organisation", 2),
            "commandes urgentes": ("Organisation", 4),
            "fixation": ("Organisation", 2),
            "jobs": ("Organisation", 2),
            "alimentation": ("Organisation", 1),
            "sr": ("Organisation", 2),
            "segment": ("Organisation", 1),
            "wsd": ("Organisation", 2),
            "journee": ("Organisation", 1),
        }

        # Build normalized keys for accent-insensitive matching
        self._normalized_keywords = {}
        for kw, (category, weight) in self.keyword_weights.items():
            normalized = remove_accents(kw).lower()
            self._normalized_keywords[normalized] = (category, weight)

        # Multi-word patterns for PhraseMatcher (high-value patterns)
        self.multi_word_patterns = {
            "Maintenance": [
                "en panne",
                "ne fonctionne pas",
                "hors service",
                "besoin réparation",
                "bruit anormal",
                "bruit bizarre",
                "fuite d'huile",
                "pièce défectueuse",
                "maintenance préventive",
                "nettoyage machine",
                "graisser machine",
                "arrêt technique",
                "bon de travail",
                "instruction 3406",
                "instruction 3407",
            ],
            "Qualité": [
                "non conforme",
                "mauvaise qualité",
                "taux de rebut",
                "contrôle qualité",
                "hors tolérance",
                "produit défectueux",
                "analyse causes",
                "défaut qualité",
                "inventaire tournant",
                "non enregistré",
                "date cible",
                "demande client",
                "fiabilité du stock",
            ],
            "Sécurité": [
                "zone dangereuse",
                "consigne sécurité",
                "choc électrique",
                "équipement protection",
                "prévention accident",
                "incident sécurité",
                "risque accident",
                "EPI manquants",
                "pas de protection",
                "absence de protection",
            ],
            "Formation": [
                "besoin formation",
                "défaut formation",
                "manque formation",
                "formation nécessaire",
                "opérateur inexpérimenté",
                "procédure mal comprise",
                "nouveau opérateur",
                "codes d'arrêt",
                "examen CADU",
                "instruction 3323",
                "recyclage nécessaire",
            ],
            "Organisation": [
                "manque coordination",
                "mauvaise organisation",
                "problème communication",
                "retard planning",
                "réunion nécessaire",
                "gestion défaillante",
                "commandes urgentes",
                "PDCA",
                "OEE-WSD",
                "actions correctives",
            ],
        }

        # Initialiser PhraseMatcher pour expressions multi-mots
        self._init_phrase_matcher()

    def _init_phrase_matcher(self):
        """Initialiser PhraseMatcher pour détection d'expressions."""
        if not self.nlp:
            self.phrase_matcher = None
            return

        self.phrase_matcher = PhraseMatcher(self.nlp.vocab, attr="LOWER")

        # Ajouter les patterns au matcher
        for category, patterns in self.multi_word_patterns.items():
            docs = [self.nlp.make_doc(p) for p in patterns]
            self.phrase_matcher.add(category, docs)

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

    def _has_negation_before(self, words: List[str], keyword_idx: int) -> bool:
        """Détecter si un mot de négation précède le mot-clé.

        Args:
            words: Liste de mots du texte
            keyword_idx: Index du mot-clé dans la liste

        Returns:
            True si un mot de négation est trouvé avant le mot-clé
        """
        # Check 3 words before the keyword
        for i in range(max(0, keyword_idx - 3), keyword_idx):
            word = words[i].lower()
            for neg in self.negation_words:
                if neg in word:
                    return True
        return False

    def detect_negation_context(self, text: str) -> Dict[str, bool]:
        """Détecter la négation par catégorie de mot-clé.

        Analyse le texte pour trouver des patterns de négation
        liés aux catégories de problème.

        Args:
            text: Texte prétraité

        Returns:
            Dict des catégories avec négation détectée
        """
        text_lower = text.lower()
        negations = {}

        negation_patterns = {
            "Maintenance": [
                "pas de maintenance",
                "sans maintenance",
                "manque maintenance",
                "pas d'entretien",
                "pas nettoyé",
                "pas nettoyée",
                "pas fonctionne",
                "ne fonctionne pas",
                "hors service",
            ],
            "Formation": [
                "pas formé",
                "pas de formation",
                "sans formation",
                "manque formation",
                "pas inscrit",
                "n'a pas fait",
                "n'a pas passé",
                "n'a pas suivi",
                "n'a jamais",
                "pas recyclee",
            ],
            "Sécurité": [
                "pas de protection",
                "sans protection",
                "EPI manquant",
                "pas de gants",
                "pas de casque",
                "pas signalisé",
                "pas sécurisé",
                "pas d'extincteur",
            ],
            "Qualité": [
                "pas conforme",
                "non conforme",
                "pas fiable",
                "pas enregistré",
                "non enregistré",
                "pas stocké",
                "pas vérifié",
            ],
            "Organisation": [
                "pas de réunion",
                "sans réunion",
                "pas tenue",
                "pas tenue régulièrement",
                "manque coordination",
                "mauvaise organisation",
            ],
        }

        for category, patterns in negation_patterns.items():
            for pattern in patterns:
                if pattern in text_lower:
                    negations[category] = True
                    break

        return negations

    def extract_keywords(self, text: str) -> List[str]:
        """Extraire mots-clés pertinents avec spaCy (lemmatisation).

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
        """Analyser le sentiment du texte avec modèle français.

        Utilise le modèle multilingual BERT fine-tuné pour l'analyse de sentiment
        français (5 étoiles -> sentiment).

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
        # Fallback si le modèle n'est pas disponible
        pipeline = get_sentiment_pipeline()
        if not NLP_AVAILABLE or pipeline is None:
            return self._analyze_sentiment_fallback(text)

        try:
            # Limiter la longueur du texte pour le modèle
            text_input = text[:512] if len(text) > 512 else text

            # Analyser avec le modèle transformer
            results = pipeline(text_input)

            if not results or not results[0]:
                return {"sentiment": "Neutre", "score": 0.0, "confiance": 0.0}

            # Le modèle retourne des scores pour chaque étoile (1-5)
            # Mapper: 1-2 étoiles = Négatif, 3 = Neutre, 4-5 = Positif
            scores = {r["label"]: r["score"] for r in results[0]}

            # Calculer score pondéré (1 étoile = -1, 5 étoiles = +1)
            weighted_score = 0.0
            total_confidence = 0.0
            for label, confidence in scores.items():
                stars = int(label.split()[0])  # "1 star" -> 1
                weighted_score += (stars - 3) / 2.0 * confidence
                total_confidence += confidence

            # Classifier le sentiment
            if weighted_score > 0.1:
                sentiment = "Positif"
            elif weighted_score < -0.1:
                sentiment = "Négatif"
            else:
                sentiment = "Neutre"

            # Confiance basée sur la différence entre les scores max et min
            max_score = max(scores.values())
            min_score = min(scores.values())
            confidence = min(max_score - min_score + 0.3, 1.0)

            return {
                "sentiment": sentiment,
                "score": round(weighted_score, 2),
                "confiance": round(confidence, 2),
            }

        except Exception:
            return self._analyze_sentiment_fallback(text)

    def _analyze_sentiment_fallback(self, text: str) -> Dict:
        """Analyse de sentiment de secours basée sur des mots-clés.

        Args:
            text: Texte à analyser

        Returns:
            Dict avec sentiment, score et confiance
        """
        text_lower = text.lower()

        # Mots-clés positifs et négatifs français
        negative_words = [
            "panne",
            "cassé",
            "défaillant",
            "problème",
            "erreur",
            "danger",
            "accident",
            "mauvais",
            "non conforme",
            "défaut",
            "urgent",
            "grave",
            "critique",
            "hors service",
            "arrêt",
            "risque",
            "incident",
            "blessure",
            "défaillance",
            "manque",
            "pas de",
            "sans",
            "ne fonctionne pas",
            "usé",
            "cassé",
            "fuite",
            "hors tolérance",
            "non enregistré",
        ]
        positive_words = [
            "bon",
            "bien",
            "excellent",
            "fonctionne",
            "correct",
            "conforme",
            "satisfaisant",
            "amélioration",
            "progrès",
            "réussi",
            "efficace",
            "performant",
            "respecté",
            "en place",
            "régulièrement",
        ]

        neg_count = sum(1 for w in negative_words if w in text_lower)
        pos_count = sum(1 for w in positive_words if w in text_lower)

        if neg_count > pos_count:
            sentiment = "Négatif"
            score = -min(neg_count * 0.2, 1.0)
        elif pos_count > neg_count:
            sentiment = "Positif"
            score = min(pos_count * 0.2, 1.0)
        else:
            sentiment = "Neutre"
            score = 0.0

        confidence = min(abs(score), 0.6)

        return {
            "sentiment": sentiment,
            "score": round(score, 2),
            "confiance": round(confidence, 2),
        }

    def classify_problem(self, text: str, keywords: List[str]) -> List[str]:
        """Classifier le type de problème avec scoring pondéré.

        Utilise spaCy lemmatization + PhraseMatcher + scoring pondéré
        pour une classification précise des commentaires d'audit.

        Logique :
        1. PhraseMatcher pour expressions multi-mots (+3 points)
        2. Keyword matching pondéré avec poids par spécificité
        3. Détection de négation (les catégories mentionnées négativement
           sont pénalisées si d'autres catégories sont mentionnées positivement)
        4. Retourne les catégories avec les 2 meilleurs scores

        Args:
            text: Texte prétraité
            keywords: Mots-clés extraits

        Returns:
            Liste des catégories détectées (max 2)
            Ex: ["Maintenance", "Formation"]
        """
        if not self.nlp:
            return self._classify_problem_fallback(text)

        doc = self.nlp(text)
        categories_scores = {}

        # 1. PhraseMatcher pour expressions multi-mots (+3 par match)
        if self.phrase_matcher:
            matches = self.phrase_matcher(doc)
            for match_id, start, end in matches:
                category = self.nlp.vocab.strings[match_id]
                categories_scores[category] = categories_scores.get(category, 0) + 3

        # 2. Scoring pondéré par keywords
        text_lower = text.lower()
        text_without_accents = remove_accents(text_lower)
        text_words = text_lower.split()
        text_lemmas = {token.lemma_.lower() for token in doc if not token.is_stop}

        for keyword, (category, weight) in self.keyword_weights.items():
            keyword_without_accents = remove_accents(keyword)

            # Single word: check in lemmas
            if " " not in keyword:
                if keyword in text_lemmas:
                    # Check if negated
                    negated = False
                    for i, word in enumerate(text_words):
                        if keyword in word:
                            if self._has_negation_before(text_words, i):
                                negated = True
                                break
                    if not negated:
                        categories_scores[category] = (
                            categories_scores.get(category, 0) + weight
                        )
                    else:
                        # Negated keyword: still mark category but reduce score
                        categories_scores[category] = categories_scores.get(
                            category, 0
                        ) + max(1, weight // 2)
            else:
                # Multi-word: check in text (accent-insensitive)
                if keyword_without_accents in text_without_accents:
                    categories_scores[category] = (
                        categories_scores.get(category, 0) + weight
                    )

        # 3. Boost scores for categories with negation context
        negations = self.detect_negation_context(text)
        for category, is_negated in negations.items():
            if is_negated and category in categories_scores:
                categories_scores[category] += 2

        # 4. Trier par score et retourner top 2
        sorted_categories = sorted(
            categories_scores.items(), key=lambda x: x[1], reverse=True
        )

        # Return categories with score > 0
        result = [cat for cat, score in sorted_categories if score > 0][:2]

        return result

    def _classify_problem_fallback(self, text: str) -> List[str]:
        """Classification de secours sans spaCy.

        Args:
            text: Texte prétraité

        Returns:
            Liste des catégories détectées
        """
        text_lower = text.lower()
        text_without_accents = remove_accents(text_lower)
        categories_scores = {}

        for keyword, (category, weight) in self.keyword_weights.items():
            keyword_without_accents = remove_accents(keyword)
            if keyword_without_accents in text_without_accents:
                categories_scores[category] = (
                    categories_scores.get(category, 0) + weight
                )

        categories_sorted = sorted(
            categories_scores.items(), key=lambda x: x[1], reverse=True
        )
        return [cat for cat, _ in categories_sorted[:2]]

    def suggest_designation(self, sentiment: str, categories: List[str]) -> str:
        """Suggérer le type de désignation (AA/DMI/DMA).

        Règles de décision :
        - Sécurité + Négatif -> DMI (urgent)
        - Maintenance/Qualité -> DMI (intervention)
        - Formation/Organisation -> AA (amélioration)

        Args:
            sentiment: Sentiment détecté
            categories: Catégories de problèmes

        Returns:
            "AA" (Amélioration) ou "DMI" (Demande Intervention)
            ou "DMA" (Demande Approvisionnement)
        """
        if sentiment == "Négatif" and "Sécurité" in categories:
            return "DMI"

        if "Maintenance" in categories or "Qualité" in categories:
            return "DMI"

        if "Formation" in categories or "Organisation" in categories:
            return "AA"

        return "AA"

    def suggest_responsable(self, categories: List[str]) -> str:
        """Suggérer le service responsable selon la catégorie.

        Args:
            categories: Liste des catégories détectées

        Returns:
            Nom du service responsable
        """
        mapping = {
            "Maintenance": "Maintenance",
            "Qualité": "QM",
            "Sécurité": "HSE",
            "Formation": "RH",
            "Organisation": "Production",
        }

        if categories:
            return mapping.get(categories[0], "Manager")

        return "Manager"

    def calculate_confidence(
        self, categories: List[Dict], sentiment_result: Dict, keywords: List[str]
    ) -> float:
        """Calculer la confiance dynamique de l'analyse NLP.

        Args:
            categories: Liste des catégories détectées avec scores
            sentiment_result: Résultat de l'analyse de sentiment
            keywords: Liste des mots-clés extraits

        Returns:
            Score de confiance entre 0 et 1
        """
        confidence_factors = []

        # Facteur 1: Nombre de catégories détectées (0-0.3)
        if categories:
            cat_confidence = min(len(categories) * 0.15, 0.3)
            confidence_factors.append(cat_confidence)

        # Facteur 2: Force du sentiment (0-0.3)
        sentiment_confidence = min(abs(sentiment_result.get("score", 0)) * 0.3, 0.3)
        confidence_factors.append(sentiment_confidence)

        # Facteur 3: Nombre de mots-clés (0-0.2)
        keyword_confidence = min(len(keywords) * 0.02, 0.2)
        confidence_factors.append(keyword_confidence)

        # Facteur 4: Confiance du modèle de sentiment (0-0.2)
        model_confidence = sentiment_result.get("confiance", 0) * 0.2
        confidence_factors.append(model_confidence)

        return round(min(sum(confidence_factors), 1.0), 2)

    def _ensemble_categories(
        self,
        rule_categories: List[str],
        ml_result: Optional[Dict],
    ) -> Tuple[List[str], float, bool]:
        """Fusionner les résultats rule-based et sklearn par vote pondéré.

        Logique d'ensemble :
        - Chaque système vote pour ses catégories
        - Les catégories sont scorées par la somme pondérée des votes
        - Un bonus d'accord est ajouté quand les deux systèmes convergent

        Args:
            rule_categories: Catégories du système rule-based
            ml_result: Résultat du classifieur sklearn (ou None)

        Returns:
            Tuple (categories, confidence, ml_used)
        """
        # Si ML n'est pas disponible, utiliser uniquement rule-based
        if not ml_result:
            return rule_categories, 0.0, False

        ml_confiances = ml_result.get("all_confiances", ml_result.get("confiances", {}))

        # Scoring par vote pondéré
        category_scores = {}

        # Votes rule-based
        for i, cat in enumerate(rule_categories):
            # Premier résultat pèse plus que le second
            weight = self.rule_weight * (1.0 if i == 0 else 0.7)
            category_scores[cat] = category_scores.get(cat, 0) + weight

        # Votes ML (pondérés par la confiance du modèle, avec seuil explicite)
        ml_categories = []
        for cat, ml_conf in ml_confiances.items():
            if float(ml_conf) < self.sk_threshold:
                continue
            ml_categories.append(cat)
            weight = self.ml_weight * float(ml_conf)
            category_scores[cat] = category_scores.get(cat, 0) + weight

        # Bonus d'accord: quand les deux systèmes donnent la même catégorie
        agreement_bonus = self.agreement_bonus
        for cat in rule_categories:
            if cat in ml_categories:
                category_scores[cat] += agreement_bonus

        # Trier de façon déterministe et retourner top N
        sorted_cats = sorted(category_scores.items(), key=lambda x: (-x[1], x[0]))
        final_categories = [cat for cat, score in sorted_cats if score >= 0.55]
        if not final_categories and sorted_cats:
            # Fallback: prendre au moins le meilleur si rien ne dépasse le seuil
            final_categories = [sorted_cats[0][0]]
        final_categories = final_categories[: self.max_categories]

        # Confiance de l'ensemble
        if sorted_cats:
            ensemble_confidence = min(sorted_cats[0][1], 1.0)
        else:
            ensemble_confidence = 0.0

        return final_categories, ensemble_confidence, bool(ml_result)

    def analyze(self, text: str) -> Optional[Dict]:
        """Analyse NLP complète d'un commentaire (pipeline hybride).

        Pipeline hybride Rule-based + sklearn :
        1. Prétraitement du texte
        2. Extraction keywords (spaCy lemmatization)
        3. Analyse sentiment (transformer sentiment)
        4. Classification rule-based (weighted keyword scoring)
        5. Classification sklearn (si disponible)
        6. Fusion ensemble (vote pondéré rule-based + ML configurables)
        7. Suggestion désignation
        8. Suggestion responsable
        9. Calcul confiance dynamique

        Args:
            text: Commentaire brut à analyser

        Returns:
            Dict avec tous les résultats ou None si texte trop court
        """
        if not text or len(text.strip()) < 10:
            return None

        try:
            # 1. Preprocessing
            clean_text = self.preprocess(text)

            # 2. Extraction keywords
            keywords = self.extract_keywords(clean_text)

            # 3. Analyse sentiment
            sentiment_result = self.analyze_sentiment(clean_text)

            # 4. Classification rule-based (weighted scoring)
            rule_categories = self.classify_problem(clean_text, keywords)

            # 5. Classification ML sklearn (si disponible)
            ml_result = None
            ml_used = False
            try:
                from app.services.sklearn_classifier import sklearn_classifier

                if sklearn_classifier.is_available():
                    ml_result = sklearn_classifier.predict(
                        text,
                        threshold=self.sk_threshold,
                        force_best=True,
                        max_categories=self.max_categories,
                    )
                    ml_used = ml_result is not None
            except Exception:
                pass  # Continue sans ML

            # 6. Fusion ensemble
            if ml_result:
                categories, ensemble_conf, ml_used = self._ensemble_categories(
                    rule_categories, ml_result
                )
            else:
                categories = rule_categories
                ensemble_conf = 0.0

            # 7. Calcul confiance (combinée)
            base_confidence = self.calculate_confidence(
                [{"category": c} for c in categories], sentiment_result, keywords
            )

            # Si ML est utilisé, combiner les confiances
            if ml_used and ml_result:
                ml_confidence = ml_result.get("confiance", 0.5)
                confidence = round(
                    base_confidence * 0.4 + ml_confidence * 0.4 + ensemble_conf * 0.2,
                    2,
                )
                confidence = min(confidence, 1.0)
            else:
                confidence = base_confidence

            # 8. Suggestion désignation
            designation = self.suggest_designation(
                sentiment_result["sentiment"], categories
            )

            # 9. Suggestion responsable
            responsable = self.suggest_responsable(categories)

            return {
                "text_original": text,
                "text_clean": clean_text,
                "keywords": keywords,
                "sentiment": sentiment_result,
                "categories": categories,
                "designation": designation,
                "responsable": responsable,
                "confiance": confidence,
                "ml_used": ml_used,
            }

        except Exception:
            return None


# Instance globale singleton
nlp_service = NLPService()
