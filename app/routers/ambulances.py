from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response, status
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.models import Ambulance
from app.schemas import AmbulanceCreate, AmbulanceList, AmbulanceRead, AmbulanceStatusUpdate

router = APIRouter(prefix="/ambulances", tags=["ambulances"])

# Alias réutilisables (syntaxe Annotated recommandée par FastAPI)
DbSession = Annotated[Session, Depends(get_db)]
AmbulanceId = Annotated[int, Path(ge=1, description="Ambulance identifier")]

NOT_FOUND_RESPONSE = {404: {"description": "Ambulance not found"}}


def get_ambulance_or_404(db: Session, ambulance_id: int) -> Ambulance:
    ambulance = crud.get_ambulance(db, ambulance_id)
    if ambulance is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ambulance not found")
    return ambulance


@router.get("", response_model=AmbulanceList, summary="List ambulances (paginated)")
def list_ambulances(
    db: DbSession,
    skip: Annotated[int, Query(ge=0, description="Number of items to skip")] = 0,
    limit: Annotated[int, Query(ge=1, le=100, description="Max items to return (1-100)")] = 20,
):
    items, total = crud.list_ambulances(db, skip=skip, limit=limit)
    return AmbulanceList(
        items=[AmbulanceRead.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{ambulance_id}",
    response_model=AmbulanceRead,
    summary="Get an ambulance by id",
    responses=NOT_FOUND_RESPONSE,
)
def get_ambulance(ambulance_id: AmbulanceId, db: DbSession):
    return get_ambulance_or_404(db, ambulance_id)


@router.post(
    "",
    response_model=AmbulanceRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new ambulance",
    responses={409: {"description": "Registration number already exists"}},
)
def create_ambulance(payload: AmbulanceCreate, db: DbSession, response: Response):
    try:
        ambulance = crud.create_ambulance(db, payload)
    except crud.DuplicateRegistrationError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An ambulance with this registration number already exists",
        ) from None
    response.headers["Location"] = f"/ambulances/{ambulance.id}"
    return ambulance


@router.put(
    "/{ambulance_id}/status",
    response_model=AmbulanceRead,
    summary="Replace an ambulance's status",
    responses=NOT_FOUND_RESPONSE,
)
def update_ambulance_status(ambulance_id: AmbulanceId, payload: AmbulanceStatusUpdate, db: DbSession):
    ambulance = get_ambulance_or_404(db, ambulance_id)
    return crud.update_status(db, ambulance, payload.status)


@router.delete(
    "/{ambulance_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an ambulance",
    responses=NOT_FOUND_RESPONSE,
)
def delete_ambulance(ambulance_id: AmbulanceId, db: DbSession) -> None:
    ambulance = get_ambulance_or_404(db, ambulance_id)
    crud.delete_ambulance(db, ambulance)