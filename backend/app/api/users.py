# backend/app/api/users.py
from fastapi import APIRouter, HTTPException
from sqlalchemy.exc import IntegrityError

from app.core.dependencies import CurrentUser, DatabaseSession
from app.models import UserProfile
from app.schemas import ProfileResponse, ProfileUpdate, UserResponse

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserResponse)
def get_my_account(user: CurrentUser):
    return user


@router.get("/me/profile", response_model=ProfileResponse)
def get_my_profile(
    user: CurrentUser,
    db: DatabaseSession,
):
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()

    if profile is None:
        profile = UserProfile(user_id=user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)

    return profile


@router.patch("/me/profile", response_model=ProfileResponse)
def update_my_profile(
    payload: ProfileUpdate,
    user: CurrentUser,
    db: DatabaseSession,
):
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()

    if profile is None:
        profile = UserProfile(user_id=user.id)
        db.add(profile)

    updates = payload.model_dump(exclude_unset=True)

    if "preferred_currency" in updates and updates["preferred_currency"]:
        updates["preferred_currency"] = updates["preferred_currency"].upper()

    for field, value in updates.items():
        setattr(profile, field, value)

    try:
        db.commit()
        db.refresh(profile)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Could not update profile.",
        ) from None

    return profile
