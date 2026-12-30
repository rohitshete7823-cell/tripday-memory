import re
from datetime import date
from typing import Literal
from pydantic import BaseModel, Field, field_validator

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE = re.compile(r"^\+?\d[\d\s-]{6,18}\d$")


class ClaimIn(BaseModel):
    guest_token: str = Field(min_length=10, max_length=2000)


class Credentials(BaseModel):
    email: str
    password: str = Field(min_length=8, max_length=128)
    home_country: str = "India"

    @field_validator("email")
    @classmethod
    def _email(cls, v):
        v = v.strip().lower()
        if not EMAIL.match(v):
            raise ValueError("Enter a valid email address")
        return v


class TripIn(BaseModel):
    city: str = "Jaipur"
    cities: list[str] | None = Field(default=None, max_length=5)
    city_days: list[int] | None = None
    start_date: date
    days: int = Field(ge=1, le=365)
    who: Literal["Solo", "Couple", "Family with kids", "Seniors"] = "Solo"
    pace: int = Field(default=4, ge=3, le=5)
    interests: list[str] = []
    avoid_steep: bool = False
    diet: Literal["Any", "Veg", "Jain", "Halal"] = "Any"


class OptimizeIn(BaseModel):
    day_index: int = Field(ge=0)
    start_place_id: int
    end_place_id: int


class ReorderIn(BaseModel):
    day_index: int = Field(ge=0)
    stop_ids: list[int]


class AddStopIn(BaseModel):
    place_id: int
    day_index: int | None = None


class LogIn(BaseModel):
    mood: int | None = Field(default=None, ge=1, le=4)
    note: str = Field(default="", max_length=2000)


class FeedbackIn(BaseModel):
    rating: int | None = Field(default=None, ge=1, le=5)
    tags: list[str] = []
    text: str = Field(default="", max_length=3000)


class FlashbackIn(BaseModel):
    channel: Literal["email", "sms"]
    destination: str
    consent: bool
    timezone: str = "Asia/Kolkata"

    @field_validator("destination")
    @classmethod
    def _dest(cls, v):
        return v.strip()


class TipIn(BaseModel):
    note: str = Field(min_length=5, max_length=500)
