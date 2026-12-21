# backend/app/api/trips.py
from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select

from app.core.dependencies import CurrentUser, DatabaseSession
from app.models import Trip
from app.schemas import TripCreate, TripResponse, TripUpdate

router = APIRouter(prefix="/trips", tags=["Trips"])


def get_owned_trip(db: DatabaseSession, trip_id: int, user_id: int) -> Trip:
    trip = db.scalar(
        select(Trip).where(
            Trip.id == trip_id,
            Trip.user_id == user_id,
        )
    )

    if trip is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trip not found.",
        )

    return trip


@router.post(
    "",
    response_model=TripResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_trip(
    payload: TripCreate,
    user: CurrentUser,
    db: DatabaseSession,
):
    trip = Trip(
        **payload.model_dump(),
        user_id=user.id,
    )

    db.add(trip)
    db.commit()
    db.refresh(trip)

    return trip


@router.get("", response_model=list[TripResponse])
def list_my_trips(
    user: CurrentUser,
    db: DatabaseSession,
):
    return db.scalars(
        select(Trip).where(Trip.user_id == user.id).order_by(Trip.created_at.desc())
    ).all()


@router.get("/{trip_id}", response_model=TripResponse)
def get_trip(
    trip_id: int,
    user: CurrentUser,
    db: DatabaseSession,
):
    return get_owned_trip(db, trip_id, user.id)


@router.patch("/{trip_id}", response_model=TripResponse)
def update_trip(
    trip_id: int,
    payload: TripUpdate,
    user: CurrentUser,
    db: DatabaseSession,
):
    trip = get_owned_trip(db, trip_id, user.id)

    updates = payload.model_dump(exclude_unset=True)

    proposed_start = updates.get("start_date", trip.start_date)
    proposed_end = updates.get("end_date", trip.end_date)

    if proposed_start is not None and proposed_end is not None and proposed_end < proposed_start:
        raise HTTPException(
            status_code=422,
            detail="End date cannot be before start date.",
        )

    for field, value in updates.items():
        setattr(trip, field, value)

    db.commit()
    db.refresh(trip)

    return trip


@router.delete("/{trip_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_trip(
    trip_id: int,
    user: CurrentUser,
    db: DatabaseSession,
):
    trip = get_owned_trip(db, trip_id, user.id)

    db.delete(trip)
    db.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)
