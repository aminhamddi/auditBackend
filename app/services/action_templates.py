"""Templates d'actions correctives pour génération automatique.

Ce service contient 30 templates pré-définis d'actions correctives
répartis en 5 catégories. Il effectue le matching entre les résultats
NLP et les templates appropriés, puis génère des actions concrètes.
"""

from typing import List, Dict, Optional


class ActionTemplates:
    """Gestionnaire de templates d'actions correctives."""

    def __init__(self):
        """Initialiser les 30 templates d'actions."""
        
        self.templates = {
            # ==========================================
            # MAINTENANCE (10 templates)
            # ==========================================
            "Maintenance": [
                {
                    "id": 1,
                    "titre": "Réparation {machine}",
                    "description": "Réparer {machine} défaillante - Problème: {probleme}",
                    "keywords": ["panne", "défaillant", "défaillante", "cassé", "cassée"],
                    "priorite": "Haute",
                },
                {
                    "id": 2,
                    "titre": "Remplacement câbles {machine}",
                    "description": "Remplacer les câbles usés de {machine}. Inspecter tous les branchements.",
                    "keywords": ["câbles", "câble", "usé", "usée", "fil"],
                    "priorite": "Haute",
                },
                {
                    "id": 3,
                    "titre": "Maintenance préventive {machine}",
                    "description": "Planifier et exécuter maintenance préventive de {machine} selon planning.",
                    "keywords": ["maintenance", "entretien", "préventif"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 4,
                    "titre": "Nettoyage et dégraissage machine",
                    "description": "Nettoyer et dégraisser {machine}. Vérifier absence de débris.",
                    "keywords": ["sale", "nettoyage", "graisse", "débris", "saleté"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 5,
                    "titre": "Calibration {machine}",
                    "description": "Calibrer {machine} selon procédure standard. Vérifier précision des mesures.",
                    "keywords": ["calibration", "réglage", "précision", "mesure"],
                    "priorite": "Haute",
                },
                {
                    "id": 6,
                    "titre": "Remplacement pièce défectueuse",
                    "description": "Identifier et remplacer la pièce défectueuse de {machine}.",
                    "keywords": ["pièce", "défectueux", "défectueuse", "composant"],
                    "priorite": "Haute",
                },
                {
                    "id": 7,
                    "titre": "Lubrification équipement",
                    "description": "Lubrifier {machine}. Vérifier niveau d'huile et graisser les points critiques.",
                    "keywords": ["huile", "lubrifiant", "graissage", "lubrification"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 8,
                    "titre": "Inspection technique complète",
                    "description": "Effectuer inspection technique complète de {machine} - {service}.",
                    "keywords": ["inspection", "contrôle", "vérification", "diagnostic"],
                    "priorite": "Haute",
                },
                {
                    "id": 9,
                    "titre": "Réparation système électrique",
                    "description": "Réparer système électrique de {machine}. Vérifier connexions et fusibles.",
                    "keywords": ["électrique", "électricité", "courant", "tension"],
                    "priorite": "Haute",
                },
                {
                    "id": 10,
                    "titre": "Mise à niveau équipement",
                    "description": "Planifier mise à niveau de {machine} (pièces obsolètes).",
                    "keywords": ["obsolète", "ancien", "vieux", "ancien"],
                    "priorite": "Moyenne",
                },
            ],
            
            # ==========================================
            # QUALITÉ (6 templates)
            # ==========================================
            "Qualité": [
                {
                    "id": 11,
                    "titre": "Contrôle qualité renforcé {service}",
                    "description": "Renforcer le contrôle qualité en {service}. Doubler la fréquence des inspections.",
                    "keywords": ["défaut", "défauts", "qualité", "contrôle"],
                    "priorite": "Haute",
                },
                {
                    "id": 12,
                    "titre": "Analyse causes non-conformités",
                    "description": "Analyser les causes racines des non-conformités: {probleme}. Appliquer méthode 5 Pourquoi.",
                    "keywords": ["non-conforme", "non conforme", "rebut"],
                    "priorite": "Haute",
                },
                {
                    "id": 13,
                    "titre": "Mise à jour procédure qualité",
                    "description": "Mettre à jour la procédure qualité {service}. Documenter les nouvelles exigences.",
                    "keywords": ["procédure", "méthode", "instruction"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 14,
                    "titre": "Formation contrôle qualité",
                    "description": "Former les opérateurs aux techniques de contrôle qualité avancées.",
                    "keywords": ["inspection", "mesure", "vérification"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 15,
                    "titre": "Audit qualité interne",
                    "description": "Planifier audit qualité interne en {service} suite aux déviations constatées.",
                    "keywords": ["audit", "évaluation", "conformité"],
                    "priorite": "Haute",
                },
                {
                    "id": 16,
                    "titre": "Amélioration process qualité",
                    "description": "Optimiser le process qualité pour réduire le taux de rebut.",
                    "keywords": ["amélioration", "optimisation", "process"],
                    "priorite": "Moyenne",
                },
            ],
            
            # ==========================================
            # SÉCURITÉ (6 templates)
            # ==========================================
            "Sécurité": [
                {
                    "id": 21,
                    "titre": "Sécurisation zone {zone}",
                    "description": "Sécuriser immédiatement la zone {zone}. Risque identifié: {probleme}",
                    "keywords": ["danger", "dangereux", "risque", "risques"],
                    "priorite": "Critique",
                },
                {
                    "id": 22,
                    "titre": "Fourniture EPI manquants",
                    "description": "Fournir les EPI manquants en {service} (casques, gants, lunettes, etc.).",
                    "keywords": ["EPI", "protection", "casque", "gants"],
                    "priorite": "Haute",
                },
                {
                    "id": 23,
                    "titre": "Sensibilisation sécurité {service}",
                    "description": "Organiser session de sensibilisation sécurité pour l'équipe {service}.",
                    "keywords": ["sécurité", "HSE", "prévention"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 24,
                    "titre": "Installation signalisation sécurité",
                    "description": "Installer signalisation de sécurité manquante en zone {zone}.",
                    "keywords": ["signalisation", "panneau", "marquage"],
                    "priorite": "Haute",
                },
                {
                    "id": 25,
                    "titre": "Vérification équipements sécurité",
                    "description": "Vérifier le bon fonctionnement de tous les équipements de sécurité (extincteurs, alarmes).",
                    "keywords": ["extincteur", "alarme", "urgence"],
                    "priorite": "Haute",
                },
                {
                    "id": 26,
                    "titre": "Correction risque accident",
                    "description": "Corriger immédiatement le risque d'accident identifié: {probleme}",
                    "keywords": ["accident", "blessure", "incident"],
                    "priorite": "Critique",
                },
            ],
            
            # ==========================================
            # FORMATION (4 templates)
            # ==========================================
            "Formation": [
                {
                    "id": 31,
                    "titre": "Formation opérateurs {machine}",
                    "description": "Former les opérateurs à l'utilisation correcte de {machine}. Durée: 1 jour.",
                    "keywords": ["formation", "apprentissage", "compétence"],
                    "priorite": "Haute",
                },
                {
                    "id": 32,
                    "titre": "Rappel procédure {service}",
                    "description": "Organiser rappel de la procédure standard en {service}. Vérifier compréhension.",
                    "keywords": ["procédure", "méthode", "instruction"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 33,
                    "titre": "Formation sécurité obligatoire",
                    "description": "Inscrire l'équipe {service} à la formation sécurité obligatoire.",
                    "keywords": ["sécurité", "HSE", "obligatoire"],
                    "priorite": "Haute",
                },
                {
                    "id": 34,
                    "titre": "Accompagnement terrain",
                    "description": "Prévoir accompagnement terrain pour les nouveaux opérateurs {service}.",
                    "keywords": ["nouveau", "débutant", "accompagnement"],
                    "priorite": "Moyenne",
                },
            ],
            
            # ==========================================
            # ORGANISATION (4 templates)
            # ==========================================
            "Organisation": [
                {
                    "id": 41,
                    "titre": "Amélioration communication inter-services",
                    "description": "Améliorer la communication entre {service} et les autres services. Mettre en place réunions hebdomadaires.",
                    "keywords": ["communication", "collaboration", "coordination"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 42,
                    "titre": "Optimisation process {service}",
                    "description": "Optimiser le process de travail en {service} pour gagner en efficacité.",
                    "keywords": ["process", "processus", "workflow"],
                    "priorite": "Basse",
                },
                {
                    "id": 43,
                    "titre": "Réorganisation planning équipe",
                    "description": "Réorganiser le planning de l'équipe {service} pour mieux répartir la charge.",
                    "keywords": ["planning", "organisation", "équipe"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 44,
                    "titre": "Standardisation méthodes travail",
                    "description": "Standardiser les méthodes de travail en {service}. Créer documents de référence.",
                    "keywords": ["standardisation", "méthode", "standard"],
                    "priorite": "Basse",
                },
            ],
        }

    def match_template(
        self, category: str, keywords: List[str], context: Dict
    ) -> Optional[Dict]:
        """Matcher le meilleur template selon catégorie et keywords.

        Args:
            category: Catégorie de problème ("Maintenance", "Qualité", etc.)
            keywords: Liste de mots-clés extraits du commentaire
            context: Contexte pour remplir variables (machine, service, etc.)

        Returns:
            Template complété ou None si catégorie inconnue
        """
        if category not in self.templates:
            return None

        # Chercher le meilleur template
        best_match = None
        best_score = 0

        for template in self.templates[category]:
            # Compter combien de keywords du template sont présents
            score = sum(
                1
                for template_kw in template["keywords"]
                if any(template_kw in keyword for keyword in keywords)
            )

            if score > best_score:
                best_score = score
                best_match = template

        # Si aucun match, prendre le premier template de la catégorie
        if not best_match:
            best_match = self.templates[category][0]

        # Remplir les variables du template
        action = self.fill_template(best_match, context)

        return action

    def fill_template(self, template: Dict, context: Dict) -> Dict:
        """Remplir les variables d'un template avec le contexte.

        Variables supportées:
        - {machine}: Nom de la machine/équipement
        - {service}: Nom du service
        - {zone}: Zone/atelier
        - {probleme}: Description courte du problème

        Args:
            template: Template avec variables {var}
            context: Dictionnaire avec valeurs des variables

        Returns:
            Action avec titre et description complétés
        """
        titre = template["titre"]
        description = template["description"]

        # Remplacer toutes les variables {var} par leur valeur
        for key, value in context.items():
            placeholder = f"{{{key}}}"
            titre = titre.replace(placeholder, str(value))
            description = description.replace(placeholder, str(value))

        return {
            "titre": titre,
            "description": description,
            "priorite": template["priorite"],
            "template_id": template["id"],
        }

    def generate_actions(
        self, nlp_result: Dict, audit_context: Dict
    ) -> List[Dict]:
        """Générer actions correctives depuis résultat NLP.

        Pipeline:
        1. Extraire catégories et keywords du résultat NLP
        2. Pour chaque catégorie, matcher le meilleur template
        3. Remplir template avec contexte audit
        4. Ajouter métadonnées (responsable, désignation, etc.)

        Args:
            nlp_result: Résultat de nlp_service.analyze()
                {
                    "categories": ["Maintenance", "Formation"],
                    "keywords": ["scanner", "câbles", ...],
                    "sentiment": {...},
                    "designation": "DMI",
                    "responsable": "Maintenance"
                }
            audit_context: Contexte de l'audit
                {
                    "machine": "scanner",
                    "service": "production",
                    "zone": "atelier A",
                    "probleme": "scanner défaillant"
                }

        Returns:
            Liste d'actions correctives générées
            [
                {
                    "titre": "Réparation scanner",
                    "description": "Réparer scanner défaillante...",
                    "type": "Maintenance",
                    "priorite": "Haute",
                    "responsable": "Maintenance",
                    "designation": "DMI",
                    "sentiment": "Négatif",
                    "source": "ai_nlp",
                    "confiance": 0.80
                }
            ]
        """
        actions = []

        # Extraire données du résultat NLP
        categories = nlp_result.get("categories", [])
        keywords = nlp_result.get("keywords", [])
        sentiment_data = nlp_result.get("sentiment", {})
        sentiment = sentiment_data.get("sentiment", "Neutre")
        designation = nlp_result.get("designation", "AA")
        responsable = nlp_result.get("responsable", "Manager")

        # Contexte pour remplissage templates
        context = {
            "machine": audit_context.get("machine", "équipement"),
            "service": audit_context.get("service", "production"),
            "zone": audit_context.get("zone", "atelier"),
            "probleme": audit_context.get("probleme", "problème détecté")[:100],
        }

        # Générer une action pour chaque catégorie détectée
        for category in categories:
            action_data = self.match_template(category, keywords, context)

            if action_data:
                # Ajouter métadonnées complètes
                action_data.update(
                    {
                        "type": category,
                        "designation": designation,
                        "responsable": responsable,
                        "sentiment": sentiment,
                        "source": "ai_nlp",
                        "confiance": 0.80,  # Confiance par défaut
                    }
                )

                actions.append(action_data)

        return actions

    def get_template_by_id(self, template_id: int) -> Optional[Dict]:
        """Récupérer un template par son ID.

        Args:
            template_id: ID du template (1-44)

        Returns:
            Template ou None si non trouvé
        """
        for category, templates in self.templates.items():
            for template in templates:
                if template["id"] == template_id:
                    return template
        return None

    def get_all_templates(self) -> Dict[str, List[Dict]]:
        """Récupérer tous les templates.

        Returns:
            Dictionnaire {categorie: [templates]}
        """
        return self.templates

    def get_templates_by_category(self, category: str) -> List[Dict]:
        """Récupérer templates d'une catégorie.

        Args:
            category: Nom de la catégorie

        Returns:
            Liste de templates ou liste vide
        """
        return self.templates.get(category, [])


# Instance globale singleton
action_templates = ActionTemplates()