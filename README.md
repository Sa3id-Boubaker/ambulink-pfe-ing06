<div align="center">

# 🚑 AmbuLink — API de gestion d'ambulances

**Évaluation technique PFE · ING-06 — Cloud-Native Platform for 500+ Ambulances**

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white)
![Docker Compose](https://img.shields.io/badge/Docker_Compose-v5-2496ED?logo=docker&logoColor=white)
![Tests](https://img.shields.io/badge/tests-29_passed_(local)-2EA44F?logo=pytest&logoColor=white)
![Partie 2](https://img.shields.io/badge/Partie_2-proposition_AWS-FF9900)

[Démarrage rapide](#6-démarrage-avec-docker-compose) ·
[Endpoints](#7-endpoints-de-lapi) ·
[Tests](#9-tests) ·
[Sécurité](#10-sécurité) ·
[📄 Plan de déploiement (PDF)](docs/deployment-plan.pdf)

</div>

---

## Vue d'ensemble

Une API REST conteneurisée de gestion d'une flotte d'ambulances, réalisée dans le
cadre de l'évaluation technique pour le stage de fin d'études chez **AmbuLink**.

| Livrable | Statut | Emplacement |
|---|---|---|
| **Partie 1** — API FastAPI, PostgreSQL, Docker Compose | ✅ Implémentée et testée | Branche [`feature/ambulance-api`](../../tree/feature/ambulance-api) |
| **Partie 2** — Plan de déploiement cloud-native (1 page A4) | 📐 Proposition d'architecture | [`docs/deployment-plan.pdf`](docs/deployment-plan.pdf) — voir [§15](#15-plan-de-déploiement-partie-2) |

> [!NOTE]
> **Données fictives uniquement.** Aucune donnée réelle de véhicule, de patient ou
> médicale n'est utilisée dans ce projet.

---

## Table des matières

1. [Présentation du projet](#1-présentation-du-projet)
2. [Architecture](#2-architecture)
3. [Technologies utilisées](#3-technologies-utilisées)
4. [Prérequis](#4-prérequis)
5. [Installation et configuration](#5-installation-et-configuration)
6. [Démarrage avec Docker Compose](#6-démarrage-avec-docker-compose)
7. [Endpoints de l'API](#7-endpoints-de-lapi)
8. [Exemples de requêtes et de réponses](#8-exemples-de-requêtes-et-de-réponses)
9. [Tests](#9-tests)
10. [Sécurité](#10-sécurité)
11. [Choix techniques et compromis](#11-choix-techniques-et-compromis)
12. [Développement local et exigences de production](#12-développement-local-et-exigences-de-production)
13. [Limites connues](#13-limites-connues)
14. [Structure du projet](#14-structure-du-projet)
15. [Plan de déploiement (Partie 2)](#15-plan-de-déploiement-partie-2)

---

## 1. Présentation du projet

L'API gère des ambulances possédant les attributs suivants :

| Champ | Type | Remarques |
|---|---|---|
| `id` | entier | Généré par PostgreSQL |
| `registration_number` | texte | Unique, 4 à 20 caractères, lettres/chiffres/tirets, stocké en majuscules |
| `status` | énumération | `AVAILABLE`, `BUSY` ou `MAINTENANCE` (par défaut `AVAILABLE`) |
| `city` | texte | 2 à 100 caractères |
| `created_at` | horodatage | UTC, défini par PostgreSQL |
| `updated_at` | horodatage | UTC, mis à jour à chaque modification |

**Objectifs principaux :** une sémantique HTTP correcte, une validation stricte des
entrées, une intégrité garantie par la base de données, la persistance des
données et une configuration de conteneurs pensée pour la production.

---

## 2. Architecture

### Conteneurs et réseau

```mermaid
flowchart LR
    client(["Client HTTP<br/>curl · Swagger UI"])
    subgraph host["Machine hôte"]
        subgraph net["Réseau Docker « ambulink-backend »"]
            api["<b>api</b><br/>FastAPI + Uvicorn<br/>non-root · lecture seule"]
            db[("<b>db</b><br/>PostgreSQL 17.12<br/>aucun port publié")]
        end
        vol[("Volume nommé<br/>ambulink-pgdata")]
    end
    client -- "127.0.0.1:8000<br/>(seul port publié)" --> api
    api -- "db:5432<br/>DNS interne" --> db
    db --- vol
```

### Parcours d'une requête (architecture en couches)

```mermaid
flowchart LR
    A["Requête HTTP"] --> B["<b>routers/</b><br/>routes · codes HTTP"]
    B --> C["<b>schemas.py</b><br/>validation Pydantic"]
    C --> D["<b>crud.py</b><br/>accès aux données"]
    D --> E["<b>models.py</b><br/>table · contraintes"]
    E --> F[("<b>PostgreSQL</b><br/>UNIQUE · CHECK · NOT NULL")]
```

- `crud.py` ne connaît rien de HTTP : il lève `DuplicateRegistrationError`,
  que le router traduit en `409 Conflict`.
- `GET /health` (*liveness*) n'interroge **pas** la base de données ;
  `GET /ready` (*readiness*) l'interroge. Une panne de la base renvoie donc
  `503` sur `/ready` sans que le processus API soit considéré comme défaillant.

---

## 3. Technologies utilisées

| Composant | Version | Rôle |
|---|---|---|
| Python | 3.12.16 (image `slim-trixie`) | Environnement d'exécution |
| FastAPI | 0.165.2 | Framework web, OpenAPI / Swagger UI |
| Uvicorn | 0.55.0 | Serveur ASGI |
| Pydantic / pydantic-settings | 2.x / 2.16.4 | Validation et configuration |
| SQLAlchemy | 2.1.10 | ORM et pool de connexions |
| psycopg (binary) | 3.3.9 | Pilote PostgreSQL |
| PostgreSQL | 17.12 (image Alpine) | Base de données relationnelle |
| pytest / httpx2 | 9.2.0 / 2.18.0 | Tests automatisés (développement uniquement) |
| Docker / Compose | Engine 29.x / Compose v5.x | Conteneurisation (versions utilisées pendant le développement) |

Les dépendances d'exécution sont épinglées dans `requirements.txt` ; les outils
de test sont épinglés séparément dans `requirements-dev.txt` et **ne sont pas**
installés dans l'image Docker.

---

## 4. Prérequis

- **Docker Desktop** (Windows/macOS) ou Docker Engine + plugin Compose (Linux)
- **Git**
- *Facultatif, pour lancer les tests ou l'API hors de Docker :* **Python 3.12**

```bash
docker --version
docker compose version
```

---

## 5. Installation et configuration

```bash
git clone https://github.com/Sa3id-Boubaker/ambulink-pfe-ing06.git
cd ambulink-pfe-ing06
git checkout feature/ambulance-api
```

Créer le fichier d'environnement local à partir du modèle :

```bash
cp .env.example .env              # Linux / macOS
Copy-Item .env.example .env       # Windows PowerShell
```

Remplacer ensuite chaque valeur `change_me` dans `.env`. Pour générer des mots
de passe robustes :

```bash
python -c "import secrets; print(secrets.token_urlsafe(24))"
```

<details>
<summary><b>Description des variables d'environnement</b></summary>

<br/>

| Variable | Utilisée par | Description |
|---|---|---|
| `POSTGRES_USER` | db | Superutilisateur d'initialisation (jamais utilisé par l'API) |
| `POSTGRES_PASSWORD` | db | Mot de passe du superutilisateur |
| `POSTGRES_DB` | db | Base de données d'initialisation |
| `APP_DB_USER` | db, api | Utilisateur applicatif dédié (créé par `db/init/`) |
| `APP_DB_PASSWORD` | db, api | Mot de passe de l'utilisateur applicatif |
| `APP_DB_NAME` | db, api | Base de données de l'application |
| `DB_HOST`, `DB_PORT` | api | Remplacées par `db:5432` dans Docker Compose |
| `ENVIRONMENT` | api | `development` ou `production` |
| `LOG_LEVEL` | api | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` |
| `ENABLE_DOCS` | api | Expose `/docs`, `/redoc` et `/openapi.json` |
| `API_PORT` | compose | Port de l'API sur l'hôte (lié à `127.0.0.1`) |

</details>

> [!IMPORTANT]
> Le vrai fichier `.env` est listé dans `.gitignore` et ne doit jamais être commité.
> L'utilisateur applicatif n'est créé **qu'au premier démarrage** sur un volume
> vide ; modifier ses identifiants ensuite nécessite de recréer le volume.

---

## 6. Démarrage avec Docker Compose

```bash
docker compose up -d --build
```

L'ordre de démarrage est garanti par les healthchecks : l'API ne démarre qu'une
fois PostgreSQL déclaré sain (*healthy*).

```bash
docker compose ps                 # les deux services doivent être « (healthy) »
docker compose logs -f api        # suivre les logs de l'API (Ctrl+C pour quitter)
docker compose logs db            # logs de la base de données
```

Facultatif — charger 20 ambulances fictives (idempotent, peut être relancé sans risque) :

```bash
docker compose exec api python -m scripts.seed
```

Arrêter l'application :

```bash
docker compose down               # supprime les conteneurs, CONSERVE le volume de données
docker compose down -v            # supprime aussi le volume et toutes les données
```

> [!WARNING]
> `docker compose down -v` supprime définitivement toutes les données de la base.

| Service | Adresse |
|---|---|
| API | <http://127.0.0.1:8000> |
| Swagger UI | <http://127.0.0.1:8000/docs> |
| ReDoc | <http://127.0.0.1:8000/redoc> |

---

## 7. Endpoints de l'API

| Méthode | Chemin | Description | Succès | Erreurs |
|---|---|---|:---:|:---:|
| `GET` | `/health` | *Liveness* : le processus API répond | 200 | — |
| `GET` | `/ready` | *Readiness* : la base est joignable | 200 | 503 |
| `GET` | `/ambulances?skip=0&limit=20` | Liste paginée des ambulances (triée par id) | 200 | 422 |
| `GET` | `/ambulances/{id}` | Détail d'une ambulance | 200 | 404, 422 |
| `POST` | `/ambulances` | Enregistrer une ambulance | 201 | 409, 422 |
| `PUT` | `/ambulances/{id}/status` | Remplacer le statut d'une ambulance | 200 | 404, 422 |
| `DELETE` | `/ambulances/{id}` | Supprimer une ambulance | 204 | 404, 422 |

> [!NOTE]
> L'endpoint de statut utilise **`PUT` au lieu du `PATCH` indiqué dans l'énoncé**.
> Ce choix délibéré est expliqué au [§11](#11-choix-techniques-et-compromis).

<details>
<summary><b>Codes de statut HTTP utilisés</b></summary>

<br/>

| Code | Signification dans cette API |
|---|---|
| 200 | Succès avec un corps de réponse |
| 201 | Créé ; l'en-tête `Location` indique l'adresse de la nouvelle ressource |
| 204 | Supprimé ; pas de corps de réponse |
| 404 | Identifiant d'ambulance inconnu |
| 405 | Méthode non autorisée (par ex. `PATCH` sur `/status`) |
| 409 | Immatriculation déjà existante (sans distinction de casse) |
| 422 | Corps, paramètre de chemin ou de requête invalide |
| 500 | Erreur inattendue — message générique, détails uniquement dans les logs |
| 503 | Base de données indisponible — message générique, détails dans les logs |

</details>

**Pagination :** `skip` ≥ 0 (par défaut 0), `limit` entre 1 et 100 (par défaut 20).
Les réponses incluent `total`, ce qui permet au client de calculer le nombre de pages.

---

## 8. Exemples de requêtes et de réponses

> [!TIP]
> Sous **Windows PowerShell 5.1**, utiliser `curl.exe` (et non `curl`, alias de
> `Invoke-WebRequest`) et échapper les guillemets internes :
> `-d '{\"status\":\"BUSY\"}'`. Swagger UI est l'alternative la plus simple.

**Créer une ambulance**

```bash
curl -i -X POST http://127.0.0.1:8000/ambulances \
  -H "Content-Type: application/json" \
  -d '{"registration_number": "amb-tn-0001", "city": "Tunis"}'
```

```http
HTTP/1.1 201 Created
location: /ambulances/1
content-type: application/json

{"id":1,"registration_number":"AMB-TN-0001","status":"AVAILABLE","city":"Tunis",
 "created_at":"2026-12-05T19:32:07.227570Z","updated_at":"2026-12-05T19:32:07.227570Z"}
```

L'immatriculation est débarrassée de ses espaces et convertie en majuscules.

<details>
<summary><b>Doublon (409) et erreur de validation (422)</b></summary>

<br/>

```bash
curl -i -X POST http://127.0.0.1:8000/ambulances \
  -H "Content-Type: application/json" \
  -d '{"registration_number": "AMB-TN-0001", "city": "Sfax"}'
```

```http
HTTP/1.1 409 Conflict

{"detail":"An ambulance with this registration number already exists"}
```

```bash
curl -i -X POST http://127.0.0.1:8000/ambulances \
  -H "Content-Type: application/json" \
  -d '{"registration_number": "AB", "city": "Tunis"}'
```

```http
HTTP/1.1 422 Unprocessable Entity

{"detail":[{"type":"string_too_short","loc":["body","registration_number"],
 "msg":"String should have at least 4 characters","input":"AB","ctx":{"min_length":4}}]}
```

</details>

<details>
<summary><b>Liste paginée, lecture, mise à jour du statut, suppression</b></summary>

<br/>

```bash
curl -s "http://127.0.0.1:8000/ambulances?skip=0&limit=2"
```

```json
{"items":[{"id":1,"registration_number":"AMB-TN-0001","status":"AVAILABLE","city":"Tunis",
  "created_at":"...","updated_at":"..."}, {"id":2, "...": "..."}],
 "total":21,"skip":0,"limit":2}
```

```bash
curl -i http://127.0.0.1:8000/ambulances/1

curl -i -X PUT http://127.0.0.1:8000/ambulances/1/status \
  -H "Content-Type: application/json" \
  -d '{"status": "BUSY"}'

curl -i -X DELETE http://127.0.0.1:8000/ambulances/1     # 204 No Content
curl -i http://127.0.0.1:8000/ambulances/1               # 404 {"detail":"Ambulance not found"}
```

</details>

<details>
<summary><b>Sondes de santé</b></summary>

<br/>

```bash
curl -i http://127.0.0.1:8000/health    # 200 {"status":"ok"}
curl -i http://127.0.0.1:8000/ready     # 200 {"status":"ready","database":"ok"}
                                        # 503 {"status":"not_ready","database":"unavailable"}
```

</details>

### Utiliser Swagger UI

1. Ouvrir <http://127.0.0.1:8000/docs>.
2. Déplier un endpoint, cliquer sur **Try it out**, modifier les paramètres ou le corps JSON.
3. Cliquer sur **Execute** et examiner le code de statut, le corps et les en-têtes
   de la réponse (par exemple l'en-tête `location` après un `POST`).
4. La section **Schemas**, en bas de page, documente `AmbulanceCreate`,
   `AmbulanceRead`, `AmbulanceStatusUpdate` et `AmbulanceList`.

---

## 9. Tests

### 9.1 Tests automatisés (pytest)

La suite contient **29 tests d'intégration** qui exercent chaque endpoint via le
`TestClient` de FastAPI, sur une **vraie base PostgreSQL** (et non SQLite) : les
contraintes de la base et la traduction en `409` sont ainsi testées telles
qu'elles fonctionnent en production. Chaque test démarre avec une table vide.

> [!IMPORTANT]
> Les tests utilisent une base dédiée nommée `ambulink_test` sur le port `5433`
> et refusent de s'exécuter si le nom de la base ne se termine pas par `_test`.

```bash
# 1. Créer un environnement virtuel et installer les dépendances de développement
python -m venv .venv
source .venv/bin/activate              # Windows : .\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt

# 2. Démarrer une base de test jetable (même image et même script d'init que Compose)
docker run -d --name ambulink-db-tests \
  --env-file .env -e APP_DB_NAME=ambulink_test \
  -p 127.0.0.1:5433:5432 \
  -v "$(pwd)/db/init:/docker-entrypoint-initdb.d:ro" \
  postgres:17.12-alpine
# Windows PowerShell : remplacer "$(pwd)/db/init" par "${PWD}\db\init" et "\" par "`"

# 3. Lancer les tests (depuis la racine du projet)
python -m pytest -v

# 4. Supprimer la base de test une fois terminé
docker rm -f -v ambulink-db-tests
```

**Résultat** (exécuté sur la machine de développement, Windows 11, Python 3.12.10) : **`29 passed`**.

**Couverture :** sondes de santé · création avec normalisation et en-tête `Location` ·
`409` sur les doublons (sans distinction de casse) · six cas de validation `422` ·
`404` et `422` en lecture · pagination et tri · remplacement du statut, idempotence
et persistance · protection contre le *mass assignment* · `405` sur `PATCH` ·
suppression · idempotence du script de seed.

### 9.2 Liste de vérification

<details>
<summary><b>Commandes pour vérifier chaque aspect du projet</b></summary>

<br/>

| À vérifier | Commande |
|---|---|
| Construction de l'image | `docker compose build` |
| Démarrage des conteneurs | `docker compose up -d --build` |
| État de santé des conteneurs | `docker compose ps` → les deux en `(healthy)` |
| Disponibilité de l'API | `curl -i http://127.0.0.1:8000/health` |
| Connexion à la base de données | `curl -i http://127.0.0.1:8000/ready` |
| Opérations CRUD | Swagger UI, ou les exemples du §8 |
| Persistance après recréation des conteneurs | `docker compose down && docker compose up -d`, puis `curl -s http://127.0.0.1:8000/ambulances` |
| Base non exposée sur l'hôte | `docker compose ps` affiche `5432/tcp` sans `->` ; une connexion à `127.0.0.1:5432` échoue |
| L'API n'a pas accès au mot de passe superutilisateur | `docker compose exec api printenv \| grep POSTGRES` → aucune sortie |
| Logs | `docker compose logs -f api` / `docker compose logs db` |
| Tests automatisés | `python -m pytest -v` |

</details>

---

## 10. Sécurité

| Domaine | Mesures en place |
|---|---|
| **Secrets et configuration** | Aucun identifiant dans le code, le Dockerfile ou Git · `.env` ignoré par Git et exclu du contexte de build (`.dockerignore`) · chaque conteneur ne reçoit que ses propres variables : l'API ne connaît jamais le mot de passe superutilisateur · configuration validée au démarrage (*fail fast*) · en `production`, refus de démarrer avec un mot de passe faible · aucune valeur de configuration affichée dans les erreurs (`hide_input_in_errors`) |
| **Base de données** | Rôle dédié non superutilisateur (`NOSUPERUSER NOCREATEDB NOCREATEROLE`), propriétaire de sa seule base · `CONNECT` retiré à `PUBLIC` · joignable uniquement depuis le réseau Docker interne · intégrité garantie par `UNIQUE`, `CHECK` et `NOT NULL` |
| **Conteneurs** | Utilisateur non-root (UID 10001) sans shell · code en lecture seule pour le processus · `read_only: true` (seul `/tmp` inscriptible, en mémoire) · `cap_drop: [ALL]` · `no-new-privileges` · port lié à `127.0.0.1` uniquement |
| **API** | Validation stricte, champs inconnus refusés (`extra="forbid"`) contre le *mass assignment* · réponses filtrées par `response_model` · messages génériques pour `500` / `503` · pagination plafonnée (`limit` ≤ 100) · Swagger désactivable (`ENABLE_DOCS=false`) |

---

## 11. Choix techniques et compromis

| Choix | Raison | Compromis |
|---|---|---|
| **`PUT /ambulances/{id}/status` au lieu de `PATCH`** | Le corps contient la représentation complète de la sous-ressource `status` : l'opération est un remplacement complet, donc **idempotente** (vérifié par un test). | S'écarte de l'énoncé, qui indique `PATCH` ; `PATCH` renvoie `405`. |
| Vrai PostgreSQL dans les tests | Teste les contraintes réelles et la traduction en `409` | Nécessite un conteneur Docker local |
| `create_all()` au démarrage | Initialisation simple et reproductible | Pas de migrations ; en production, **Alembic** |
| Utilisateur applicatif créé par `db/init` | Moindre privilège | Ne s'exécute qu'au premier démarrage sur un volume vide |
| L'utilisateur applicatif est propriétaire de sa base | Permet `create_all()` | En production : utilisateur de migration (DDL) distinct de l'utilisateur d'exécution (DML) |
| `VARCHAR + CHECK` pour `status` plutôt qu'un `ENUM` natif | Plus facile à faire évoluer | Un peu moins auto-documenté dans la base |
| Identifiants entiers | Simples et lisibles | Prévisibles ; des UUID conviendraient mieux à un système distribué |
| Unicité garantie par la base, traduite en `409` | Atomique, sans *race condition* | Dépend du nom de la contrainte |
| Pagination par décalage (`skip`/`limit`) | Simple et universelle | Plus lente sur de très grandes tables (pagination par curseur à l'échelle) |
| `environment:` avec interpolation plutôt que `env_file:` | Moindre privilège pour les secrets | Variables listées explicitement pour chaque service |
| `python:3.12-slim` plutôt qu'Alpine | Paquets précompilés (glibc), aucun compilateur | Image ≈ 259 Mo sur disque (≈ 62 Mo compressée) |
| Dockerfile à une seule étape | Rien à compiler | *Multi-stage* si une dépendance à compiler était ajoutée |
| Un processus Uvicorn par conteneur | Montée en charge par réplicas (cloud-native) | Débit d'un conteneur non mesuré |
| SQLAlchemy synchrone dans des endpoints `def` | Plus simple ; exécutés dans un pool de threads | Une pile asynchrone gérerait davantage d'E/S concurrentes |
| Tags épinglés plutôt que des digests | Lisibles, reçoivent les correctifs de sécurité | Pas reproductible au bit près ; en production : digests + Dependabot/Renovate |

---

## 12. Développement local et exigences de production

Ce dépôt est un **prototype de développement local**. Un déploiement en
production nécessiterait en plus :

| Domaine | Ce prototype | Exigence en production |
|---|---|---|
| Secrets | Fichier `.env`, non commité | Gestionnaire de secrets, rotation régulière |
| Transport | HTTP en clair sur `127.0.0.1` | TLS via reverse proxy / load balancer ; TLS vers la base |
| Authentification | Aucune (hors périmètre) | Authentification, autorisation, limitation de débit |
| Documentation de l'API | Activée | `ENABLE_DOCS=false` ou accès restreint |
| Gestion du schéma | `create_all()` | Migrations versionnées (Alembic) |
| Base de données | Un seul conteneur, volume local | PostgreSQL managé / répliqué, sauvegardes, supervision |
| Images | Construites localement | Registre privé, épinglage par digest, scan de vulnérabilités |
| Ressources | Aucune limite, un seul réplica | Limites CPU/mémoire, plusieurs réplicas derrière un load balancer |
| Observabilité | `docker compose logs` | Logs structurés et centralisés, métriques, alertes |
| Capacité | **Aucun test de charge** | Tests de charge avant toute affirmation de capacité |

Ces exigences sont détaillées dans le plan de déploiement de la Partie 2 ([§15](#15-plan-de-déploiement-partie-2)).

---

## 13. Limites connues

> [!WARNING]
> **Aucun test de charge n'a été réalisé.** Ce prototype **n'affirme pas** pouvoir
> gérer une flotte de plus de 500 ambulances ; cela nécessiterait des tests de
> charge et de performance.

- Pas d'authentification, d'autorisation ni de limitation de débit (hors périmètre de la Partie 1).
- Pas de TLS ; l'API est destinée à un usage local uniquement.
- Pas de migrations de schéma (`create_all()` ne modifie jamais une table existante).
- `updated_at` est mis à jour par l'ORM ; un `UPDATE` SQL direct ne le modifierait pas (il faudrait un trigger).
- Pagination par décalage ; pas de filtre par statut ou par ville.
- Les identifiants entiers sont prévisibles.
- Un seul réplica de l'API ; pas de limites de ressources ; pas de sauvegarde du volume de données.
- Les logs sont en texte brut, non structurés.
- Les tests nécessitent un conteneur Docker local ; pas encore de pipeline CI.
- Les identifiants de la base d'un volume existant ne peuvent pas être modifiés via le seul `.env`.

---

## 14. Structure du projet

```
ambulink-pfe-ing06/
├── app/
│   ├── __init__.py
│   ├── main.py              # Application FastAPI, lifespan, gestion des erreurs, /health, /ready
│   ├── config.py            # Configuration lue depuis les variables d'environnement (validée)
│   ├── database.py          # Engine, pool de connexions, sessions, vérification readiness
│   ├── models.py            # Modèle SQLAlchemy et contraintes de la base
│   ├── schemas.py           # Schémas Pydantic des requêtes et réponses
│   ├── crud.py              # Couche d'accès aux données (aucune connaissance de HTTP)
│   └── routers/
│       ├── __init__.py
│       └── ambulances.py    # Routes /ambulances
├── db/
│   └── init/
│       └── 01-create-app-user.sh   # Crée l'utilisateur dédié (premier démarrage uniquement)
├── docs/
│   └── deployment-plan.pdf  # Partie 2 : plan de déploiement (1 page A4)
├── scripts/
│   └── seed.py              # Chargement idempotent de données fictives
├── tests/
│   ├── conftest.py          # Préparation de la base de test et fixtures
│   └── test_api.py          # 29 tests d'intégration
├── Dockerfile
├── docker-compose.yml
├── requirements.txt         # Dépendances d'exécution (épinglées)
├── requirements-dev.txt     # Dépendances de test (épinglées, absentes de l'image)
├── .dockerignore
├── .gitignore
├── .gitattributes           # Force les fins de ligne LF (les scripts shell tournent sous Linux)
├── .env.example             # Modèle de configuration (sans secrets)
└── README.md
```

> [!NOTE]
> Le code (Partie 1) se trouve sur la branche `feature/ambulance-api` ; le README
> et le dossier `docs/` (Partie 2) se trouvent sur `main`.

**Différences avec la structure suggérée, et pourquoi :**

| Ajout | Raison |
|---|---|
| `db/init/` | Crée un rôle de base de données dédié, non superutilisateur (moindre privilège) |
| `tests/conftest.py` | Emplacement standard de pytest pour les fixtures partagées |
| `requirements-dev.txt` | Garde les outils de test hors de l'image de production |
| `.gitattributes` | Empêche les fins de ligne Windows (CRLF) de casser le script shell dans le conteneur Linux |
| `docs/` | Contient le livrable de la Partie 2 |

---

## 15. Plan de déploiement (Partie 2)

<div align="center">

### [📄 Consulter le plan de déploiement (PDF, 1 page A4)](docs/deployment-plan.pdf)

</div>

> [!IMPORTANT]
> **Proposition d'architecture future — non implémentée.** Aucune ressource AWS,
> aucun cluster Kubernetes ni aucun pipeline n'a été créé. Toutes les valeurs
> chiffrées (réplicas, seuils, RPO/RTO) sont des hypothèses à valider.

### Vue simplifiée de l'architecture proposée

```mermaid
flowchart LR
    amb(["Ambulances"]) -- HTTPS --> alb["Application<br/>Load Balancer"]
    alb --> eks["<b>Amazon EKS</b><br/>pods FastAPI · 3 AZ<br/>HPA 3 → 10"]
    eks --> rds[("<b>Amazon RDS</b><br/>PostgreSQL Multi-AZ")]
    ci["Jenkins → ECR → Helm"] -. déploiement .-> eks
    eks -. métriques et logs .-> mon["Prometheus · Grafana<br/>Alertmanager · Loki"]
    rds -. sauvegardes · PITR 30 j .-> bkp["Sauvegardes RDS<br/>export S3 optionnel"]
```

### Les quatre domaines couverts

| Domaine | Proposition |
|---|---|
| **Environnements de déploiement** | DEV (Docker Compose existant), STAGING et PROD sur Amazon EKS, isolés dans des comptes AWS distincts ; livraison avec Jenkins, Trivy, Amazon ECR, Helm et Terraform |
| **Scalabilité et haute disponibilité** | Pods FastAPI répartis sur 3 zones de disponibilité avec autoscaling (HPA), Application Load Balancer en HTTPS, Amazon RDS PostgreSQL Multi-AZ |
| **Supervision et alertes** | Prometheus, Grafana, Alertmanager et Loki |
| **Sauvegarde et reprise** | Sauvegardes automatiques RDS avec restauration à un instant donné (PITR), rétention de 30 jours, objectifs proposés RPO 5 min et RTO 30 min |

**Lien avec la Partie 1 :** le plan réutilise directement les endpoints existants
`/health` (sonde liveness) et `/ready` (sonde readiness), ainsi que le
durcissement déjà en place (utilisateur non-root, système de fichiers en lecture
seule, configuration par variables d'environnement).

**Évolutions de l'application nécessaires avant la production**, non
implémentées : exposition de métriques (`/metrics`), logs structurés,
migrations Alembic, authentification et limitation de débit, puis tests de
charge pour valider la capacité.

---

<div align="center">

Réalisé par [**Sa3id-Boubaker**](https://github.com/Sa3id-Boubaker) · Évaluation technique PFE AmbuLink · ING-06 · Décembre 2026

</div>
