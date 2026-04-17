"""Migration: Ajouter ai_identity_key + index unique partiel pour actions NLP."""

import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import text
from app.database import engine


def migrate():
    """Ajouter colonne et index d'idempotence pour les actions NLP."""
    print("Migration: Ajout ai_identity_key sur actions_correctives...")

    with engine.connect() as conn:
        column_exists = conn.execute(
            text(
                """
                SELECT 1
                FROM information_schema.columns
                WHERE table_name = 'actions_correctives'
                AND column_name = 'ai_identity_key'
                """
            )
        ).fetchone()

        if not column_exists:
            conn.execute(
                text(
                    "ALTER TABLE actions_correctives ADD COLUMN ai_identity_key VARCHAR(64)"
                )
            )
            conn.commit()
            print("  Colonne ai_identity_key ajoutee.")
        else:
            print("  Colonne ai_identity_key deja presente.")

        index_exists = conn.execute(
            text(
                """
                SELECT 1
                FROM pg_indexes
                WHERE tablename = 'actions_correctives'
                AND indexname = 'uq_actions_ai_identity_nlp'
                """
            )
        ).fetchone()

        if not index_exists:
            conn.execute(
                text(
                    """
                    CREATE UNIQUE INDEX uq_actions_ai_identity_nlp
                    ON actions_correctives (ai_identity_key)
                    WHERE source = 'ai_nlp' AND ai_identity_key IS NOT NULL
                    """
                )
            )
            conn.commit()
            print("  Index unique partiel uq_actions_ai_identity_nlp ajoute.")
        else:
            print("  Index uq_actions_ai_identity_nlp deja present.")

    print("Migration terminee.")


if __name__ == "__main__":
    migrate()
