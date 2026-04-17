"""Migration: Ajouter les colonnes NLP à la table questions."""

import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import text
from app.database import engine


def migrate():
    """Ajouter les colonnes ai_nlp_enabled et ai_nlp_keywords si elles n'existent pas."""
    print("Migration: Ajout des colonnes NLP à la table questions...")

    with engine.connect() as conn:
        # Vérifier si les colonnes existent déjà
        columns_check = conn.execute(
            text(
                """
                SELECT column_name
                FROM information_schema.columns
                WHERE table_name = 'questions'
                AND column_name IN ('ai_nlp_enabled', 'ai_nlp_keywords')
            """
            )
        ).fetchall()

        existing = {row[0] for row in columns_check}

        if "ai_nlp_enabled" not in existing:
            print("  Ajout de la colonne ai_nlp_enabled...")
            conn.execute(
                text(
                    "ALTER TABLE questions ADD COLUMN ai_nlp_enabled BOOLEAN DEFAULT TRUE NOT NULL"
                )
            )
            conn.commit()
            print("  Colonne ai_nlp_enabled ajoutée.")
        else:
            print("  Colonne ai_nlp_enabled déjà présente.")

        if "ai_nlp_keywords" not in existing:
            print("  Ajout de la colonne ai_nlp_keywords...")
            conn.execute(
                text("ALTER TABLE questions ADD COLUMN ai_nlp_keywords TEXT[]")
            )
            conn.commit()
            print("  Colonne ai_nlp_keywords ajoutée.")
        else:
            print("  Colonne ai_nlp_keywords déjà présente.")

    print("Migration terminée !")


if __name__ == "__main__":
    migrate()
