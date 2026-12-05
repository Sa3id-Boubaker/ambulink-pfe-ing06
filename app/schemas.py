import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import AmbulanceStatus

_REGISTRATION_RE = re.compile(r"[A-Z0-9-]+")


class AmbulanceCreate(BaseModel):
    """Corps de POST /ambulances."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    registration_number: str = Field(
        min_length=4,
        max_length=20,
        description="Fictitious registration number (letters, digits, hyphens).",
        examples=["AMB-TN-0001"],
    )
    status: AmbulanceStatus = Field(
        default=AmbulanceStatus.AVAILABLE,
        description="Initial status (defaults to AVAILABLE).",
    )
    city: str = Field(min_length=2, max_length=100, examples=["Tunis"])

    @field_validator("registration_number")
    @classmethod
    def normalize_registration_number(cls, value: str) -> str:
        value = value.upper()
        if not _REGISTRATION_RE.fullmatch(value):
            raise ValueError("must contain only letters, digits and hyphens")
        return value


class AmbulanceStatusUpdate(BaseModel):
    """Corps de PATCH /ambulances/{id}/status."""

    model_config = ConfigDict(extra="forbid")

    status: AmbulanceStatus


class AmbulanceRead(BaseModel):
    """Représentation renvoyée au client."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    registration_number: str
    status: AmbulanceStatus
    city: str
    created_at: datetime
    updated_at: datetime


class AmbulanceList(BaseModel):
    """Réponse paginée de GET /ambulances."""

    items: list[AmbulanceRead]
    total: int
    skip: int
    limit: int