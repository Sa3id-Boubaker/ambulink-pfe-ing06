import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError

from app import models  # noqa: F401 - enregistre les modèles dans Base.metadata
from app.config import get_settings
from app.database import Base, check_database_connection, engine
from app.routers import ambulances

settings = get_settings()

logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("ambulink")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Code exécuté au démarrage (avant yield) et à l'arrêt (après yield)."""
    logger.info("Démarrage : création des tables manquantes (create_all)")
    Base.metadata.create_all(bind=engine)
    yield
    logger.info("Arrêt : fermeture du pool de connexions")
    engine.dispose()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Prototype REST API for ambulance fleet management (fictitious data only). "
        "AmbuLink PFE technical assessment — ING-06."
    ),
    lifespan=lifespan,
    # Documentation désactivable par variable d'environnement (ENABLE_DOCS=false)
    docs_url="/docs" if settings.enable_docs else None,
    redoc_url="/redoc" if settings.enable_docs else None,
    openapi_url="/openapi.json" if settings.enable_docs else None,
)

app.include_router(ambulances.router)


# ---------- Gestionnaires d'erreurs globaux ----------

@app.exception_handler(OperationalError)
async def database_unavailable_handler(request: Request, exc: OperationalError) -> JSONResponse:
    """Base injoignable pendant une requête : 503, sans détail technique."""
    logger.error(
        "Database unavailable on %s %s: %s",
        request.method, request.url.path, exc.__class__.__name__,
    )
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"detail": "Service temporarily unavailable"},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Filet de sécurité : 500 générique ; la stack trace va dans les logs uniquement."""
    logger.error("Unhandled error on %s %s", request.method, request.url.path, exc_info=exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )


# ---------- Sondes de santé ----------

@app.get("/health", tags=["health"], summary="Liveness: the API process is running")
def health() -> dict[str, str]:
    """Ne vérifie PAS la base de données (voir /ready)."""
    return {"status": "ok"}


@app.get(
    "/ready",
    tags=["health"],
    summary="Readiness: the database is reachable",
    responses={503: {"description": "Database unavailable"}},
)
def ready() -> JSONResponse:
    if check_database_connection():
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={"status": "ready", "database": "ok"},
        )
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"status": "not_ready", "database": "unavailable"},
    )