"""Configuration de l'application, lue depuis les variables d'environnement.

Ordre de priorité (du plus fort au plus faible) :
1. Variables d'environnement réelles (ex. injectées par Docker Compose)
2. Fichier .env (pratique en développement local)
3. Valeurs par défaut définies ci-dessous
"""
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

MIN_PRODUCTION_PASSWORD_LENGTH = 16
WEAK_PASSWORD_MARKERS = ("change_me", "changeme", "password", "postgres", "admin")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",             # ignore POSTGRES_*, API_PORT (destinées à Compose/db)
        hide_input_in_errors=True,  # ne JAMAIS afficher les valeurs (mots de passe) dans les erreurs
    )

    # --- Application ---
    app_name: str = "AmbuLink Ambulance API"
    app_version: str = "0.1.0"
    environment: Literal["development", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    enable_docs: bool = True

    # --- Base de données (pas de valeur par défaut pour les identifiants) ---
    db_host: str = Field(default="127.0.0.1", min_length=1)
    db_port: int = Field(default=5432, ge=1, le=65535)
    app_db_user: str = Field(min_length=1)
    app_db_password: SecretStr
    app_db_name: str = Field(min_length=1)

    @model_validator(mode="after")
    def check_security(self) -> "Settings":
        """Mot de passe jamais vide ; en production, refuser un mot de passe faible."""
        password = self.app_db_password.get_secret_value()
        if not password:
            raise ValueError("APP_DB_PASSWORD must not be empty")

        if self.environment != "production":
            return self

        if len(password) < MIN_PRODUCTION_PASSWORD_LENGTH or any(
            marker in password.lower() for marker in WEAK_PASSWORD_MARKERS
        ):
            raise ValueError(
                "APP_DB_PASSWORD is too weak for production "
                f"(min {MIN_PRODUCTION_PASSWORD_LENGTH} chars, no default/placeholder value)"
            )
        return self


@lru_cache
def get_settings() -> Settings:
    """Renvoie une instance unique de Settings (lue une seule fois)."""
    return Settings()