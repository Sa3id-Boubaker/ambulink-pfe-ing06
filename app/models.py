import enum
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Enum, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class AmbulanceStatus(enum.StrEnum):
    """Statuts possibles. StrEnum : chaque membre EST une chaîne ("AVAILABLE")."""

    AVAILABLE = "AVAILABLE"
    BUSY = "BUSY"
    MAINTENANCE = "MAINTENANCE"


class Ambulance(Base):
    __tablename__ = "ambulances"
    __table_args__ = (
        # Noms explicites : messages d'erreur lisibles et gestion du 409 à l'étape 5.
        UniqueConstraint("registration_number", name="uq_ambulances_registration_number"),
        CheckConstraint(
            "length(trim(registration_number)) > 0",
            name="ck_ambulances_registration_not_empty",
        ),
        CheckConstraint("length(trim(city)) > 0", name="ck_ambulances_city_not_empty"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    registration_number: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[AmbulanceStatus] = mapped_column(
        Enum(
            AmbulanceStatus,
            name="ck_ambulances_status",
            native_enum=False,      # VARCHAR + CHECK plutôt qu'un type ENUM PostgreSQL
            create_constraint=True, # génère le CHECK (status IN (...))
            length=20,
        ),
        nullable=False,
        default=AmbulanceStatus.AVAILABLE,
        server_default=AmbulanceStatus.AVAILABLE.value,
    )
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    def __repr__(self) -> str:
        return f"<Ambulance id={self.id} reg={self.registration_number} status={self.status}>"