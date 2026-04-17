"""Migration: Ajouter target_percentage à la table projects."""

import os
import sys

# Ajouter le répertoire racine au chemin
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from app.database import engine


def migrate():
    print("Migration: Ajout de target_percentage à la table projects...")

    with engine.connect() as conn:
        # Vérifier si la colonne existe déjà
        result = conn.execute(
            text(
                "SELECT column_name FROM information_schema.columns WHERE table_name = 'projects' AND column_name = 'target_percentage'"
            )
        ).fetchone()

        if not result:
            print("  Ajout de la colonne target_percentage...")
            conn.execute(
                text(
                    "ALTER TABLE projects ADD COLUMN target_percentage DECIMAL(5, 2) DEFAULT 0.85"
                )
            )
            conn.commit()
            print("  Colonne target_percentage ajoutée.")
        else:
            print("  Colonne target_percentage déjà présente.")

    print("Migration terminée !")


if __name__ == "__main__":
    migrate()
