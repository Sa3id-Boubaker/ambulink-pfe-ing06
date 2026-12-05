"""Populate the database with FICTITIOUS ambulance records (idempotent).

No real vehicle, patient or medical data is used.

Usage (Docker Compose):
    docker compose exec api python -m scripts.seed
"""
from itertools import cycle

from sqlalchemy.dialects.postgresql import insert

from app.database import Base, engine
from app.models import Ambulance, AmbulanceStatus
from app.schemas import AmbulanceCreate

SEED_COUNT = 20
CITIES = ["Tunis", "Sfax", "Sousse", "Kairouan", "Bizerte", "Gabes", "Ariana", "Nabeul"]
STATUSES = [
    AmbulanceStatus.AVAILABLE,
    AmbulanceStatus.AVAILABLE,
    AmbulanceStatus.BUSY,
    AmbulanceStatus.MAINTENANCE,
]


def build_seed_records() -> list[dict]:
    """Génère des enregistrements déterministes, validés par le même schéma que l'API."""
    cities, statuses = cycle(CITIES), cycle(STATUSES)
    return [
        AmbulanceCreate(
            registration_number=f"AMB-SEED-{index:03d}",
            city=next(cities),
            status=next(statuses),
        ).model_dump()
        for index in range(1, SEED_COUNT + 1)
    ]


def main() -> None:
    Base.metadata.create_all(bind=engine)
    records = build_seed_records()
    statement = (
        insert(Ambulance)
        .values(records)
        .on_conflict_do_nothing(index_elements=["registration_number"])
        .returning(Ambulance.id)  # PostgreSQL renvoie uniquement les lignes réellement insérées
    )
    with engine.begin() as connection:  # transaction : commit automatique, rollback en cas d'erreur
        inserted = len(connection.execute(statement).scalars().all())

    print(
        f"Seed complete: {inserted} inserted, "
        f"{len(records) - inserted} already present ({len(records)} seed records)."
    )


if __name__ == "__main__":
    main()