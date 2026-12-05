#!/bin/bash
# Exécuté UNE SEULE FOIS par l'image officielle postgres,
# au premier démarrage sur un volume de données vide.
# Crée un utilisateur applicatif dédié (non superutilisateur)
# et la base de données dont il est propriétaire.
set -euo pipefail

: "${APP_DB_USER:?APP_DB_USER doit être défini}"
: "${APP_DB_PASSWORD:?APP_DB_PASSWORD doit être défini}"
: "${APP_DB_NAME:?APP_DB_NAME doit être défini}"

psql -v ON_ERROR_STOP=1 \
     --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
     -v app_user="$APP_DB_USER" \
     -v app_password="$APP_DB_PASSWORD" \
     -v app_db="$APP_DB_NAME" <<'EOSQL'
CREATE ROLE :"app_user" WITH LOGIN PASSWORD :'app_password'
    NOSUPERUSER NOCREATEDB NOCREATEROLE;
CREATE DATABASE :"app_db" OWNER :"app_user";
REVOKE ALL ON DATABASE :"app_db" FROM PUBLIC;
EOSQL

echo "Utilisateur applicatif '${APP_DB_USER}' et base '${APP_DB_NAME}' créés."