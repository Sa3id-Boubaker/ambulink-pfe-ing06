from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Ambulance, AmbulanceStatus
from app.schemas import AmbulanceCreate

REGISTRATION_UNIQUE_CONSTRAINT = "uq_ambulances_registration_number"


class DuplicateRegistrationError(Exception):
    """L'immatriculation existe déjà (violation de la contrainte UNIQUE)."""


def _violated_constraint(exc: IntegrityError) -> str | None:
    """Nom de la contrainte violée, fourni par PostgreSQL via psycopg."""
    diag = getattr(exc.orig, "diag", None)
    return getattr(diag, "constraint_name", None)


def list_ambulances(db: Session, skip: int, limit: int) -> tuple[list[Ambulance], int]:
    total = db.scalar(select(func.count()).select_from(Ambulance)) or 0
    stmt = select(Ambulance).order_by(Ambulance.id).offset(skip).limit(limit)
    return list(db.scalars(stmt)), total


def get_ambulance(db: Session, ambulance_id: int) -> Ambulance | None:
    return db.get(Ambulance, ambulance_id)


def create_ambulance(db: Session, data: AmbulanceCreate) -> Ambulance:
    ambulance = Ambulance(**data.model_dump())
    db.add(ambulance)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if _violated_constraint(exc) == REGISTRATION_UNIQUE_CONSTRAINT:
            raise DuplicateRegistrationError(data.registration_number) from exc
        raise  # autre violation : on ne la masque pas
    db.refresh(ambulance)  # recharge id, created_at, updated_at générés par PostgreSQL
    return ambulance


def update_status(db: Session, ambulance: Ambulance, status: AmbulanceStatus) -> Ambulance:
    ambulance.status = status
    db.commit()
    db.refresh(ambulance)  # recharge updated_at
    return ambulance


def delete_ambulance(db: Session, ambulance: Ambulance) -> None:
    db.delete(ambulance)
    db.commit()