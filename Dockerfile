# syntax=docker/dockerfile:1

# ---- Image de base : légère et épinglée (version Python + distribution Debian) ----
FROM python:3.12.16-slim-trixie

# ---- Réglages Python adaptés aux conteneurs ----
# PYTHONDONTWRITEBYTECODE : pas de fichiers .pyc (inutiles ici, et le code est en lecture seule)
# PYTHONUNBUFFERED        : logs affichés immédiatement (docker logs en temps réel)
# PIP_NO_CACHE_DIR        : pas de cache pip dans l'image (gain de place)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# ---- Utilisateur non-root, UID/GID fixes, sans shell de connexion ----
RUN groupadd --system --gid 10001 app \
 && useradd --system --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app

# ---- Dépendances AVANT le code : cette couche reste en cache tant que
#      requirements.txt ne change pas ----
COPY requirements.txt .
RUN pip install -r requirements.txt

# ---- Code de l'application (appartient à root : lisible, mais non modifiable par 'app') ----
COPY app ./app
COPY scripts ./scripts

USER app

EXPOSE 8000

# Forme « exec » (tableau JSON) : uvicorn est le processus PID 1 et reçoit SIGTERM
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]