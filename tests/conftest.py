"""Fixtures pytest partagées.

Les tests utilisent une VRAIE base PostgreSQL dédiée (ambulink_test, port 5433),
jamais la base de développement : la table est vidée avant chaque test.
"""
import os

# Doit s'exécuter AVANT tout import de 'app' : les settings et l'engine
# sont créés au moment de l'import. setdefault() laisse une CI les surcharger.
os.environ.setdefault("DB_HOST", "127.0.0.1")
os.environ.setdefault("DB_PORT", "5433")
os.environ.setdefault("APP_DB_NAME", "ambulink_test")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.database import engine  # noqa: E402
from app.main import app  # noqa: E402

# Garde-fou : ne JAMAIS vider une base qui ne serait pas une base de test.
if not get_settings().app_db_name.endswith("_test"):
    pytest.exit(
        "Safety stop: tests must run against a database whose name ends with '_test'.",
        returncode=1,
    )


@pytest.fixture(scope="session")
def client():
    """Client HTTP de test, partagé par toute la session.

    Le bloc 'with' exécute le lifespan de l'application (create_all).
    """
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def clean_database(client):
    """Avant CHAQUE test : table vide et compteur d'ID remis à 1."""
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE TABLE ambulances RESTART IDENTITY"))
    yield