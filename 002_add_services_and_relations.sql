-- Script de migration (Option 3 : Table de jonction)
-- Exécution recommandée via pgAdmin ou la ligne de commande psql

BEGIN;

-- 1. Création de la table 'services'
CREATE TABLE IF NOT EXISTS services (
    id SERIAL PRIMARY KEY,
    nom VARCHAR NOT NULL UNIQUE,
    responsable_defaut VARCHAR,
    actif BOOLEAN DEFAULT TRUE,
    ordre_affichage INTEGER,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITHOUT TIME ZONE
);

-- 2. Création de la table de jonction 'question_services'
CREATE TABLE IF NOT EXISTS question_services (
    question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    service_id INTEGER NOT NULL REFERENCES services(id) ON DELETE CASCADE,
    PRIMARY KEY (question_id, service_id)
);

-- 3. Peupler la table 'services' avec les données uniques existantes
-- On extrait les noms uniques depuis users.service et on les insère
INSERT INTO services (nom)
SELECT DISTINCT service FROM users WHERE service IS NOT NULL AND service != ''
ON CONFLICT (nom) DO NOTHING;

-- On extrait aussi les noms uniques depuis le tableau questions.responsables
-- (unnest permet de transformer le tableau en lignes)
INSERT INTO services (nom)
SELECT DISTINCT unnest(responsables) FROM questions WHERE responsables IS NOT NULL
ON CONFLICT (nom) DO NOTHING;

-- 4. Migration des Utilisateurs (users)
-- Ajouter la colonne service_id
ALTER TABLE users ADD COLUMN IF NOT EXISTS service_id INTEGER REFERENCES services(id);

-- Mettre à jour service_id en faisant correspondre le texte
UPDATE users u
SET service_id = s.id
FROM services s
WHERE u.service = s.nom;

-- Supprimer l'ancienne colonne texte
ALTER TABLE users DROP COLUMN IF EXISTS service;

-- 5. Migration des Questions (questions)
-- Remplir la table de jonction en mappant le texte du tableau vers l'ID du service
INSERT INTO question_services (question_id, service_id)
SELECT q.id, s.id
FROM questions q, unnest(q.responsables) AS r(nom_service)
JOIN services s ON s.nom = r.nom_service
WHERE q.responsables IS NOT NULL
ON CONFLICT DO NOTHING;

-- Supprimer l'ancienne colonne tableau
ALTER TABLE questions DROP COLUMN IF EXISTS responsables;

COMMIT;
