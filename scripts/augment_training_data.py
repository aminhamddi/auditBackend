"""Script d'augmentation de données pour le classifieur NLP.

Ce script prend les 46 échantillons réels du checklist d'audit
et génère des variations augmentées pour entraîner un classifieur XGBoost.

Techniques d'augmentation:
1. Remplacement de synonymes
2. Variation de templates
3. Injection de contexte
4. Mélange de mots-clés
"""

import json
import random
import os
from typing import List, Dict

# Dictionnaire de synonymes français pour le domaine OEE
SYNONYMS = {
    "machine": ["équipement", "poste", "station", "outil"],
    "vérifier": ["contrôler", "s'assurer", "valider", "inspecter"],
    "assurer": ["garantir", "veiller", "s'assurer", "maintenir"],
    "formation": ["recyclage", "apprentissage", "initiation", "sensibilisation"],
    "opérateur": ["collaborateur", "technicien", "ouvrier", "employé"],
    "procédure": ["instruction", "méthode", "processus", "protocole"],
    "résultat": ["performance", "score", "indicateur", "taux"],
    "objectif": ["cible", "but", "goal", "ambition"],
    "réunion": ["meeting", "point", "briefing", "session"],
    "suivi": ["pilotage", "monitoring", "tracking", "surveillance"],
    "paramètre": ["réglage", "configuration", "setting", "valeur"],
    "vitesse": ["cadence", "rapidité", "tempo"],
    "stock": ["inventaire", "réserve", "approvisionnement"],
    "données": ["informations", "éléments", "chiffres", "data"],
    "équipement": ["matériel", "appareil", "dispositif", "machine"],
    "outil": ["instrument", "accessoire", "matériel"],
    "qualité": ["conformité", "standard", "niveau"],
    "sécurité": ["protection", "prévention", "HSE"],
    "maintenance": ["entretien", "réparation", "upkeep"],
    "amélioration": ["optimisation", "progression", "upgrade"],
    "organisation": ["gestion", "management", "coordination"],
    "planification": ["scheduling", "planification", "organisation"],
    "document": ["formulaire", "fiche", "registre"],
    "standard": ["norme", "règle", "spécification"],
    "respect": ["conformité", "application", "adoption"],
}

# Templates de variation pour les actions correctives
ACTION_TEMPLATES = {
    "Formation": [
        "Organiser une formation de recyclage sur {topic}",
        "Former les opérateurs à {topic}",
        "Prévoir une session de recyclage sur {topic}",
        "Planifier une formation sur {topic}",
        "Organiser un rappel de formation sur {topic}",
    ],
    "Maintenance": [
        "Assurer la maintenance de {topic}",
        "Effectuer les réparations nécessaires sur {topic}",
        "Vérifier et corriger {topic}",
        "Planifier l'entretien de {topic}",
        "Contrôler l'état de {topic}",
    ],
    "Qualité": [
        "Contrôler la qualité de {topic}",
        "Assurer la conformité de {topic}",
        "Vérifier la fiabilité de {topic}",
        "Renforcer le contrôle sur {topic}",
        "Améliorer la qualité de {topic}",
    ],
    "Organisation": [
        "Organiser le suivi de {topic}",
        "Mettre en place un plan pour {topic}",
        "Améliorer la gestion de {topic}",
        "Standardiser les procédures de {topic}",
        "Optimiser le processus de {topic}",
    ],
    "Sécurité": [
        "Renforcer la sécurité de {topic}",
        "Vérifier les risques liés à {topic}",
        "Assurer la protection sur {topic}",
        "Mettre en place des mesures pour {topic}",
        "Sensibiliser sur les risques de {topic}",
    ],
}


def load_training_data(input_path: str) -> List[Dict]:
    """Charger les données d'entraînement originales."""
    with open(input_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["samples"]


def synonym_replacement(text: str, n: int = 2) -> str:
    """Remplacer n mots par leurs synonymes.

    Args:
        text: Texte à augmenter
        n: Nombre de remplacements à effectuer

    Returns:
        Texte avec synonymes remplacés
    """
    words = text.split()
    new_words = words.copy()

    # Trouver les mots qui ont des synonymes
    replaceable = []
    for i, word in enumerate(words):
        word_lower = word.lower().rstrip("s.,;:!?")
        if word_lower in SYNONYMS:
            replaceable.append(i)

    if not replaceable:
        return text

    # Remplacer jusqu'à n mots
    indices = random.sample(replaceable, min(n, len(replaceable)))
    for idx in indices:
        word_lower = words[idx].lower().rstrip("s.,;:!?")
        if word_lower in SYNONYMS:
            synonym = random.choice(SYNONYMS[word_lower])
            # Garder la casse originale
            if words[idx][0].isupper():
                synonym = synonym.capitalize()
            new_words[idx] = synonym

    return " ".join(new_words)


def keyword_shuffle(keywords: List[str]) -> List[str]:
    """Mélanger l'ordre des mots-clés.

    Args:
        keywords: Liste de mots-clés

    Returns:
        Liste mélangée avec éventuellement un synonyme ajouté
    """
    shuffled = keywords.copy()
    random.shuffle(shuffled)

    # Ajouter parfois un synonyme d'un mot-clé existant
    if random.random() > 0.5 and shuffled:
        for kw in shuffled:
            kw_lower = kw.lower()
            if kw_lower in SYNONYMS:
                synonym = random.choice(SYNONYMS[kw_lower])
                if synonym not in shuffled:
                    shuffled.append(synonym)
                    break

    return shuffled


def generate_variations(sample: Dict, num_variations: int = 3) -> List[Dict]:
    """Générer des variations d'un échantillon.

    Args:
        sample: Échantillon original
        num_variations: Nombre de variations à générer

    Returns:
        Liste d'échantillons augmentés
    """
    variations = []
    categories = sample["categories"]

    for i in range(num_variations):
        # Variation 1: Remplacement de synonymes dans le point d'audit
        audit_point = synonym_replacement(sample["audit_point"], n=random.randint(1, 3))

        # Variation 2: Variation de l'action corrective
        if categories and categories[0] in ACTION_TEMPLATES:
            template = random.choice(ACTION_TEMPLATES[categories[0]])
            # Extraire un topic de l'action originale
            action_words = sample["corrective_action"].split()
            topic = (
                " ".join(action_words[2:5])
                if len(action_words) > 4
                else " ".join(action_words[1:3])
            )
            corrective_action = template.format(topic=topic)
        else:
            corrective_action = synonym_replacement(
                sample["corrective_action"], n=random.randint(1, 2)
            )

        # Variation 3: Mélange des mots-clés
        keywords = keyword_shuffle(sample["keywords"])

        variation = {
            "id": f"{sample['id']}_aug_{i + 1}",
            "audit_point": audit_point,
            "corrective_action": corrective_action,
            "categories": categories,
            "designation": sample["designation"],
            "keywords": keywords,
            "augmented": True,
            "source_id": sample["id"],
        }
        variations.append(variation)

    return variations


def augment_dataset(input_path: str, output_path: str, variations_per_sample: int = 4):
    """Augmenter le dataset complet.

    Args:
        input_path: Chemin vers le fichier JSON original
        output_path: Chemin vers le fichier augmenté
        variations_per_sample: Nombre de variations par échantillon
    """
    # Charger les données originales
    samples = load_training_data(input_path)
    print(f"Échantillons originaux: {len(samples)}")

    # Ajouter les originaux avec flag
    augmented_samples = []
    for sample in samples:
        sample_copy = sample.copy()
        sample_copy["augmented"] = False
        augmented_samples.append(sample_copy)

    # Générer les variations
    for sample in samples:
        variations = generate_variations(sample, variations_per_sample)
        augmented_samples.extend(variations)

    print(f"Échantillons après augmentation: {len(augmented_samples)}")

    # Sauvegarder
    output_data = {
        "metadata": {
            "version": "1.0",
            "augmented": True,
            "original_samples": len(samples),
            "total_samples": len(augmented_samples),
            "variations_per_sample": variations_per_sample,
            "techniques": [
                "synonym_replacement",
                "template_variation",
                "keyword_shuffle",
            ],
        },
        "samples": augmented_samples,
    }

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)

    print(f"Données augmentées sauvegardées dans: {output_path}")

    # Statistiques par catégorie
    category_counts = {}
    for sample in augmented_samples:
        for cat in sample["categories"]:
            category_counts[cat] = category_counts.get(cat, 0) + 1

    print("\nDistribution par catégorie:")
    for cat, count in sorted(category_counts.items()):
        print(f"  {cat}: {count}")


if __name__ == "__main__":
    input_file = "data/nlp_training/audit_training_data.json"
    output_file = "data/nlp_training/augmented_data.json"

    random.seed(42)  # Pour la reproductibilité
    augment_dataset(input_file, output_file, variations_per_sample=4)
