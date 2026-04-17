"""Templates d'actions correctives pour génération automatique.

Ce service contient 76 templates pré-définis d'actions correctives
répartis en 5 catégories. Il effectue le matching entre les résultats
NLP et les templates appropriés, puis génère des actions concrètes.

Templates basés sur le checklist d'audit OEE réel.
"""

from typing import List, Dict, Optional


class ActionTemplates:
    """Gestionnaire de templates d'actions correctives."""

    def __init__(self):
        """Initialiser les 76 templates d'actions."""

        self.templates = {
            # ==========================================
            # MAINTENANCE (20 templates)
            # ==========================================
            "Maintenance": [
                {
                    "id": 1,
                    "titre": "Réparation {machine}",
                    "description": "Réparer {machine} défaillante - Problème: {probleme}",
                    "keywords": [
                        "panne",
                        "défaillant",
                        "défaillante",
                        "cassé",
                        "cassée",
                    ],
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
                    "keywords": [
                        "inspection",
                        "contrôle",
                        "vérification",
                        "diagnostic",
                    ],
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
                {
                    "id": 11,
                    "titre": "État 5S machines découpage",
                    "description": "Assurer un bon état 5S des machines de découpage. Nettoyer et organiser l'espace de travail.",
                    "keywords": [
                        "5S",
                        "état",
                        "découpage",
                        "organisation",
                        "nettoyage",
                    ],
                    "priorite": "Moyenne",
                },
                {
                    "id": 12,
                    "titre": "Respect standard LTPM",
                    "description": "Assurer le respect du standard LTPM selon l'instruction 3406.",
                    "keywords": ["LTPM", "standard", "instruction 3406", "norme"],
                    "priorite": "Haute",
                },
                {
                    "id": 13,
                    "titre": "Maintenance préventive machines coupe",
                    "description": "Assurer le bon déroulement de la maintenance préventive des machines de coupe et le suivi du résultat MTBF.",
                    "keywords": ["préventive", "coupe", "MTBF", "planification"],
                    "priorite": "Haute",
                },
                {
                    "id": 14,
                    "titre": "Vérification état machines",
                    "description": "Vérifier l'état des machines: table, guide pour le fil, scanner, zone rouge/verte pour l'outil.",
                    "keywords": ["état", "table", "scanner", "outil", "équipement"],
                    "priorite": "Haute",
                },
                {
                    "id": 15,
                    "titre": "Asservissement équipements mesure",
                    "description": "Assurer la disponibilité des équipements de mesure: traction, micromètre, règle sur la machine.",
                    "keywords": [
                        "mesure",
                        "traction",
                        "micromètre",
                        "règle",
                        "calibration",
                    ],
                    "priorite": "Haute",
                },
                {
                    "id": 16,
                    "titre": "Retour outils et kits joints",
                    "description": "Assurer le bon retour des outils et des kits joints. Respecter la procédure de gestion.",
                    "keywords": ["outils", "kits", "joints", "retour", "gestion"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 17,
                    "titre": "Déclaration temps arrêt technique",
                    "description": "Assurer une déclaration fiable des temps d'arrêt technique dans le système et dans le bon de travail.",
                    "keywords": [
                        "arrêt",
                        "technique",
                        "déclaration",
                        "temps",
                        "bon de travail",
                    ],
                    "priorite": "Haute",
                },
                {
                    "id": 18,
                    "titre": "Réglage paramètres PR machine",
                    "description": "Faire le réglage conforme des paramètres PR de la machine selon l'instruction 3407.",
                    "keywords": ["réglage", "paramètres", "PR", "instruction 3407"],
                    "priorite": "Haute",
                },
                {
                    "id": 19,
                    "titre": "Respect vitesses recommandées",
                    "description": "S'assurer du respect des vitesses recommandées sur les machines.",
                    "keywords": ["vitesse", "recommandée", "respect", "conformité"],
                    "priorite": "Haute",
                },
                {
                    "id": 20,
                    "titre": "Vérification vitesse pivotement terrage",
                    "description": "S'assurer que la vitesse de pivotement et de terrage soit vérifiée au début de chaque commande.",
                    "keywords": [
                        "pivotement",
                        "terrage",
                        "vitesse",
                        "vérification",
                        "commande",
                    ],
                    "priorite": "Haute",
                },
            ],
            # ==========================================
            # QUALITÉ (12 templates)
            # ==========================================
            "Qualité": [
                {
                    "id": 21,
                    "titre": "Contrôle qualité renforcé {service}",
                    "description": "Renforcer le contrôle qualité en {service}. Doubler la fréquence des inspections.",
                    "keywords": ["défaut", "défauts", "qualité", "contrôle"],
                    "priorite": "Haute",
                },
                {
                    "id": 22,
                    "titre": "Analyse causes non-conformités",
                    "description": "Analyser les causes racines des non-conformités: {probleme}. Appliquer méthode 5 Pourquoi.",
                    "keywords": ["non-conforme", "non conforme", "rebut"],
                    "priorite": "Haute",
                },
                {
                    "id": 23,
                    "titre": "Mise à jour procédure qualité",
                    "description": "Mettre à jour la procédure qualité {service}. Documenter les nouvelles exigences.",
                    "keywords": ["procédure", "méthode", "instruction"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 24,
                    "titre": "Formation contrôle qualité",
                    "description": "Former les opérateurs aux techniques de contrôle qualité avancées.",
                    "keywords": ["inspection", "mesure", "vérification"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 25,
                    "titre": "Audit qualité interne",
                    "description": "Planifier audit qualité interne en {service} suite aux déviations constatées.",
                    "keywords": ["audit", "évaluation", "conformité"],
                    "priorite": "Haute",
                },
                {
                    "id": 26,
                    "titre": "Amélioration process qualité",
                    "description": "Optimiser le process qualité pour réduire le taux de rebut.",
                    "keywords": ["amélioration", "optimisation", "process"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 27,
                    "titre": "Concordance données CAO OEE",
                    "description": "Assurer que les données CAO et OEE soient concordantes. Vérifier la cohérence des bases.",
                    "keywords": ["CAO", "OEE", "concordance", "données", "base"],
                    "priorite": "Haute",
                },
                {
                    "id": 28,
                    "titre": "Gestion base de données Access",
                    "description": "Organiser une formation de recyclage sur Access pour assurer une bonne manipulation de la base.",
                    "keywords": [
                        "Access",
                        "base de données",
                        "manipulation",
                        "système",
                    ],
                    "priorite": "Moyenne",
                },
                {
                    "id": 29,
                    "titre": "Formation Power BI reporting",
                    "description": "Organiser une formation de recyclage sur Power BI pour le reporting OEE.",
                    "keywords": ["Power BI", "reporting", "indicateurs", "tableau"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 30,
                    "titre": "Fiabilité stock",
                    "description": "Assurer une bonne fiabilité du stock. Vérifier les écarts et corriger.",
                    "keywords": ["stock", "fiabilité", "écarts", "inventaire"],
                    "priorite": "Haute",
                },
                {
                    "id": 31,
                    "titre": "Produits non enregistrés",
                    "description": "S'assurer que tous les produits soient enregistrés et ne dépassent pas 2h hors système.",
                    "keywords": [
                        "non enregistré",
                        "not stored",
                        "hors système",
                        "délai",
                    ],
                    "priorite": "Haute",
                },
                {
                    "id": 32,
                    "titre": "Respect dates cibles",
                    "description": "Assurer le respect et le suivi des dates cibles (target dates).",
                    "keywords": ["date cible", "target", "délai", "respect"],
                    "priorite": "Haute",
                },
            ],
            # ==========================================
            # SÉCURITÉ (6 templates)
            # ==========================================
            "Sécurité": [
                {
                    "id": 41,
                    "titre": "Sécurisation zone {zone}",
                    "description": "Sécuriser immédiatement la zone {zone}. Risque identifié: {probleme}",
                    "keywords": ["danger", "dangereux", "risque", "risques"],
                    "priorite": "Critique",
                },
                {
                    "id": 42,
                    "titre": "Fourniture EPI manquants",
                    "description": "Fournir les EPI manquants en {service} (casques, gants, lunettes, etc.).",
                    "keywords": ["EPI", "protection", "casque", "gants"],
                    "priorite": "Haute",
                },
                {
                    "id": 43,
                    "titre": "Sensibilisation sécurité {service}",
                    "description": "Organiser session de sensibilisation sécurité pour l'équipe {service}.",
                    "keywords": ["sécurité", "HSE", "prévention"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 44,
                    "titre": "Installation signalisation sécurité",
                    "description": "Installer signalisation de sécurité manquante en zone {zone}.",
                    "keywords": ["signalisation", "panneau", "marquage"],
                    "priorite": "Haute",
                },
                {
                    "id": 45,
                    "titre": "Vérification équipements sécurité",
                    "description": "Vérifier le bon fonctionnement de tous les équipements de sécurité (extincteurs, alarmes).",
                    "keywords": ["extincteur", "alarme", "urgence"],
                    "priorite": "Haute",
                },
                {
                    "id": 46,
                    "titre": "Correction risque accident",
                    "description": "Corriger immédiatement le risque d'accident identifié: {probleme}",
                    "keywords": ["accident", "blessure", "incident"],
                    "priorite": "Critique",
                },
            ],
            # ==========================================
            # FORMATION (20 templates)
            # ==========================================
            "Formation": [
                {
                    "id": 51,
                    "titre": "Formation opérateurs {machine}",
                    "description": "Former les opérateurs à l'utilisation correcte de {machine}. Durée: 1 jour.",
                    "keywords": ["formation", "apprentissage", "compétence"],
                    "priorite": "Haute",
                },
                {
                    "id": 52,
                    "titre": "Rappel procédure {service}",
                    "description": "Organiser rappel de la procédure standard en {service}. Vérifier compréhension.",
                    "keywords": ["procédure", "méthode", "instruction"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 53,
                    "titre": "Formation sécurité obligatoire",
                    "description": "Inscrire l'équipe {service} à la formation sécurité obligatoire.",
                    "keywords": ["sécurité", "HSE", "obligatoire"],
                    "priorite": "Haute",
                },
                {
                    "id": 54,
                    "titre": "Accompagnement terrain",
                    "description": "Prévoir accompagnement terrain pour les nouveaux opérateurs {service}.",
                    "keywords": ["nouveau", "débutant", "accompagnement"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 55,
                    "titre": "Rappel objectifs OEE",
                    "description": "Faire un rappel sur les objectifs OEE pour les responsables segment.",
                    "keywords": ["objectif OEE", "rappel", "responsable", "segment"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 56,
                    "titre": "Simulations objectifs OEE",
                    "description": "Faire des simulations OEE et les communiquer aux équipes.",
                    "keywords": ["simulation", "objectif", "OEE", "coordinateur"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 57,
                    "titre": "Affichage objectifs machines",
                    "description": "Afficher les objectifs OEE sur les machines qui n'en ont pas.",
                    "keywords": ["affichage", "objectif", "machine", "définition"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 58,
                    "titre": "Rappel résultat OEE national",
                    "description": "Faire un rappel sur le résultat national (country) OEE Tunisie.",
                    "keywords": ["résultat", "OEE", "Tunisie", "country", "national"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 59,
                    "titre": "Rappel objectifs opérateurs",
                    "description": "Faire un rappel des objectifs OEE pour les opérateurs: segment et machine du jour-1.",
                    "keywords": [
                        "opérateur",
                        "objectif",
                        "segment",
                        "machine",
                        "résultat",
                    ],
                    "priorite": "Moyenne",
                },
                {
                    "id": 60,
                    "titre": "Formation recyclage OEE opérateurs",
                    "description": "Organiser une formation de recyclage sur l'OEE pour les opérateurs: performance, disponibilité, setupTime, code OEE.",
                    "keywords": [
                        "formation",
                        "recyclage",
                        "OEE",
                        "opérateur",
                        "performance",
                    ],
                    "priorite": "Haute",
                },
                {
                    "id": 61,
                    "titre": "Formation codes arrêt",
                    "description": "Refaire une formation de recyclage pour une saisie correcte des codes d'arrêt.",
                    "keywords": ["codes", "arrêt", "saisie", "formation", "recyclage"],
                    "priorite": "Haute",
                },
                {
                    "id": 62,
                    "titre": "Examen CADU annuel",
                    "description": "S'assurer que tous les opérateurs aient passé l'examen CADU chaque année selon l'instruction 3323.",
                    "keywords": ["CADU", "examen", "annuel", "instruction 3323"],
                    "priorite": "Haute",
                },
                {
                    "id": 63,
                    "titre": "Test requalification semestriel",
                    "description": "S'assurer que tous les opérateurs aient passé le test de requalification chaque semestre selon l'instruction 3323.",
                    "keywords": [
                        "requalification",
                        "test",
                        "semestre",
                        "instruction 3323",
                    ],
                    "priorite": "Haute",
                },
                {
                    "id": 64,
                    "titre": "Formation prime OPEX",
                    "description": "Organiser une formation de recyclage sur les procédures d'obtention de la prime OPEX.",
                    "keywords": ["OPEX", "prime", "procédure", "obtention"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 65,
                    "titre": "Formation OEE Live",
                    "description": "Assurer l'installation et l'exploitation de OEE Live. Former les utilisateurs.",
                    "keywords": [
                        "OEE Live",
                        "installation",
                        "exploitation",
                        "logiciel",
                    ],
                    "priorite": "Moyenne",
                },
                {
                    "id": 66,
                    "titre": "Méthode calcul OEE-J1-G4",
                    "description": "Organiser une formation de recyclage sur la méthode de calcul OEE-J1-G4.",
                    "keywords": ["calcul", "OEE-J1-G4", "méthode", "formule"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 67,
                    "titre": "Procédures désactivation shift jour",
                    "description": "Formation de recyclage sur les règles et procédures de désactivation par shift et day.",
                    "keywords": ["désactivation", "shift", "day", "jour", "procédure"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 68,
                    "titre": "Procédures désactivation machine",
                    "description": "Formation de recyclage sur les règles et procédures de désactivation par machine.",
                    "keywords": ["désactivation", "machine", "règles", "procédure"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 69,
                    "titre": "Procédures mise en rebut",
                    "description": "Formation de recyclage sur les règles et les procédures de mise en rebut des équipements.",
                    "keywords": ["mise en rebut", "équipement", "procédure", "règles"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 70,
                    "titre": "Procédures transfert équipements",
                    "description": "Formation de recyclage sur les règles et les procédures de transfert des équipements.",
                    "keywords": ["transfert", "équipement", "procédure", "règles"],
                    "priorite": "Moyenne",
                },
            ],
            # ==========================================
            # ORGANISATION (18 templates)
            # ==========================================
            "Organisation": [
                {
                    "id": 81,
                    "titre": "Amélioration communication inter-services",
                    "description": "Améliorer la communication entre {service} et les autres services. Mettre en place réunions hebdomadaires.",
                    "keywords": ["communication", "collaboration", "coordination"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 82,
                    "titre": "Optimisation process {service}",
                    "description": "Optimiser le process de travail en {service} pour gagner en efficacité.",
                    "keywords": ["process", "processus", "workflow"],
                    "priorite": "Basse",
                },
                {
                    "id": 83,
                    "titre": "Réorganisation planning équipe",
                    "description": "Réorganiser le planning de l'équipe {service} pour mieux répartir la charge.",
                    "keywords": ["planning", "organisation", "équipe"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 84,
                    "titre": "Standardisation méthodes travail",
                    "description": "Standardiser les méthodes de travail en {service}. Créer documents de référence.",
                    "keywords": ["standardisation", "méthode", "standard"],
                    "priorite": "Basse",
                },
                {
                    "id": 85,
                    "titre": "Réunion journalière OEE",
                    "description": "Assurer que la réunion journalière se tienne régulièrement avec toutes les parties prenantes.",
                    "keywords": ["réunion", "journalière", "prenantes", "quotidien"],
                    "priorite": "Haute",
                },
                {
                    "id": 86,
                    "titre": "Présence services annexe réunion",
                    "description": "Assurer la présence de tous les services concernés à la réunion journalière.",
                    "keywords": ["services", "annexe", "présence", "réunion"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 87,
                    "titre": "Plan suivi actions correctives",
                    "description": "Assurer la mise en place d'un plan de suivi des actions correctives.",
                    "keywords": ["plan", "suivi", "actions", "correctives"],
                    "priorite": "Haute",
                },
                {
                    "id": 88,
                    "titre": "Partage résultats OEE",
                    "description": "Partager et interpréter régulièrement les résultats OEE (journalière/mensuel).",
                    "keywords": ["partage", "résultats", "OEE", "interprétation"],
                    "priorite": "Haute",
                },
                {
                    "id": 89,
                    "titre": "Mise à jour PDCA OEE-WSD",
                    "description": "Mettre à jour le PDCA OEE-WSD.",
                    "keywords": ["PDCA", "OEE-WSD", "mise à jour", "cycle"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 90,
                    "titre": "Formulaires WI3366",
                    "description": "Savoir quand et comment remplir le formulaire WI3366. Formation de recyclage.",
                    "keywords": ["WI3366", "formulaire", "remplissage", "document"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 91,
                    "titre": "Formulaires mise en rebut WSD",
                    "description": "Savoir quand et comment remplir le formulaire de mise en rebut WSD.",
                    "keywords": ["WSD", "mise en rebut", "formulaire", "document"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 92,
                    "titre": "Gestion commandes urgentes",
                    "description": "Assurer une bonne gestion des commandes urgentes.",
                    "keywords": ["commandes", "urgentes", "gestion", "priorité"],
                    "priorite": "Haute",
                },
                {
                    "id": 93,
                    "titre": "Fixation jobs machines",
                    "description": "Assurer une fixation optimale des jobs sur les machines.",
                    "keywords": ["fixation", "jobs", "machines", "application"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 94,
                    "titre": "Inventaire tournant pagode",
                    "description": "Assurer le bon déroulement de l'inventaire tournant au niveau du pagode.",
                    "keywords": ["inventaire", "tournant", "pagode", "stock"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 95,
                    "titre": "Cohérence cartes demande client",
                    "description": "S'assurer que les cartes et la demande client soient cohérentes.",
                    "keywords": ["cartes", "demande", "client", "cohérence"],
                    "priorite": "Haute",
                },
                {
                    "id": 96,
                    "titre": "Alimentation SR",
                    "description": "Assurer une bonne alimentation des SR.",
                    "keywords": ["alimentation", "SR", "approvisionnement"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 97,
                    "titre": "Chantiers amélioration OEE",
                    "description": "Lancer des chantiers d'amélioration de l'OEE et en assurer le suivi.",
                    "keywords": ["chantiers", "amélioration", "OEE", "projet"],
                    "priorite": "Moyenne",
                },
                {
                    "id": 98,
                    "titre": "PDCA OEE segment",
                    "description": "Prévoir un PDCA OEE segment avec suivi des actions.",
                    "keywords": ["PDCA", "segment", "OEE", "suivi", "actions"],
                    "priorite": "Moyenne",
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

    def _calculate_template_confidence(
        self, template: Dict, keywords: List[str], nlp_result: Dict
    ) -> float:
        """Calculer la confiance du matching template.

        Args:
            template: Template sélectionné
            keywords: Mots-clés extraits du commentaire
            nlp_result: Résultat NLP complet

        Returns:
            Score de confiance entre 0 et 1
        """
        confidence_factors = []

        # Facteur 1: Ratio de mots-clés du template trouvés (0-0.4)
        template_keywords = template.get("keywords", [])
        if template_keywords:
            matched = sum(
                1 for tk in template_keywords if any(tk in kw for kw in keywords)
            )
            keyword_ratio = matched / len(template_keywords)
            confidence_factors.append(keyword_ratio * 0.4)

        # Facteur 2: Confiance du NLP (0-0.3)
        nlp_confidence = nlp_result.get("confiance", 0.5)
        confidence_factors.append(nlp_confidence * 0.3)

        # Facteur 3: Nombre de catégories détectées (0-0.15)
        categories = nlp_result.get("categories", [])
        if categories:
            confidence_factors.append(0.15)

        # Facteur 4: Force du sentiment (0-0.15)
        sentiment_data = nlp_result.get("sentiment", {})
        sentiment_score = abs(sentiment_data.get("score", 0))
        confidence_factors.append(sentiment_score * 0.15)

        return round(min(sum(confidence_factors), 1.0), 2)

    def generate_actions(self, nlp_result: Dict, audit_context: Dict) -> List[Dict]:
        """Générer actions correctives depuis résultat NLP.

        Pipeline:
        1. Extraire catégories et keywords du résultat NLP
        2. Pour chaque catégorie, matcher le meilleur template
        3. Remplir template avec contexte audit
        4. Ajouter métadonnées (responsable, désignation, etc.)

        Args:
            nlp_result: Résultat de nlp_service.analyze()
            audit_context: Contexte de l'audit

        Returns:
            Liste d'actions correctives générées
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
                # Calculer confiance dynamique
                template_confidence = self._calculate_template_confidence(
                    action_data, keywords, nlp_result
                )

                # Ajouter métadonnées complètes
                action_data.update(
                    {
                        "type": category,
                        "designation": designation,
                        "responsable": responsable,
                        "sentiment": sentiment,
                        "source": "ai_nlp",
                        "confiance": template_confidence,
                    }
                )

                actions.append(action_data)

        return actions

    def get_template_by_id(self, template_id: int) -> Optional[Dict]:
        """Récupérer un template par son ID.

        Args:
            template_id: ID du template (1-98)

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
