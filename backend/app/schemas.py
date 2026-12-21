# backend/app/schemas.py
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, max_length=150)
    phone: str | None = Field(default=None, max_length=30)
    home_city: str | None = Field(default=None, max_length=100)
    travel_style: str | None = Field(default=None, max_length=80)
    preferred_currency: str | None = Field(default=None, min_length=3, max_length=3)


class ProfileResponse(BaseModel):
    full_name: str | None
    phone: str | None
    home_city: str | None
    travel_style: str | None
    preferred_currency: str

    model_config = ConfigDict(from_attributes=True)


class TripCreate(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    destination: str = Field(min_length=2, max_length=160)
    start_date: date | None = None
    end_date: date | None = None
    budget_usd: float | None = Field(default=None, gt=0)
    travelers: int = Field(default=1, ge=1, le=50)
    notes: str | None = Field(default=None, max_length=5000)

    @model_validator(mode="after")
    def validate_dates(self):
        if (
            self.start_date is not None
            and self.end_date is not None
            and self.end_date < self.start_date
        ):
            raise ValueError("End date cannot be before start date.")
        return self


class TripUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=160)
    destination: str | None = Field(default=None, min_length=2, max_length=160)
    start_date: date | None = None
    end_date: date | None = None
    budget_usd: float | None = Field(default=None, gt=0)
    travelers: int | None = Field(default=None, ge=1, le=50)
    status: str | None = Field(default=None, pattern="^(planning|booked|completed|cancelled)$")
    notes: str | None = Field(default=None, max_length=5000)


class TripResponse(BaseModel):
    id: int
    title: str
    destination: str
    start_date: date | None
    end_date: date | None
    budget_usd: float | None
    travelers: int
    status: str
    notes: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TravelPlanRequest(BaseModel):
    interests: list[str] = Field(default_factory=list, max_length=12)
    travel_style: str | None = Field(default=None, max_length=80)
    pace: Literal["relaxed", "moderate", "packed"] = "moderate"
    accommodation_preference: str | None = Field(default=None, max_length=100)
    transport_preference: str | None = Field(default=None, max_length=100)
    dietary_requirements: list[str] = Field(default_factory=list, max_length=10)
    accessibility_requirements: str | None = Field(default=None, max_length=500)
    special_requests: str | None = Field(default=None, max_length=1500)
    duration_days: int | None = Field(default=None, ge=1, le=31)


class TravelPlanResponse(BaseModel):
    id: int
    trip_id: int
    status: Literal["pending", "running", "completed", "failed"]
    request_data: dict
    destination_research: dict | None
    budget_analysis: dict | None
    itinerary: dict | None
    validation: dict | None
    final_plan: dict | None
    model_name: str | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None

    model_config = ConfigDict(from_attributes=True)
