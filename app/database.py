import logging
from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

logger = logging.getLogger("ambulink.database")
settings = get_settings()

# URL.create() échappe correctement les caractères spéciaux du mot de passe,
# contrairement à une f-string "postgresql://user:pass@host/db".
DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=settings.app_db_user,
    password=settings.app_db_password.get_secret_value(),
    host=settings.db_host,
    port=settings.db_port,
    database=settings.app_db_name,
)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,   # teste la connexion avant de la réutiliser
    pool_size=5,          # connexions gardées ouvertes en permanence
    max_overflow=10,      # connexions supplémentaires en cas de pic
    connect_args={"connect_timeout": 5},  # secondes : échoue vite si la base est injoignable
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Classe parente de tous les modèles SQLAlchemy (étape 4)."""


def get_db() -> Generator[Session, None, None]:
    """Dépendance FastAPI : une session par requête, toujours fermée."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_connection() -> bool:
    """Exécute SELECT 1 ; renvoie False sans lever d'exception."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception as exc:  # noqa: BLE001 - on veut tout capturer ici
        # Détail technique dans les LOGS, jamais dans la réponse HTTP.
        logger.warning("Base de données injoignable : %s", exc.__class__.__name__)
        return False