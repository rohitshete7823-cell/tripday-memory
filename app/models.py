from datetime import date, datetime
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from .core import Base, utcnow


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(300))
    home_country: Mapped[str] = mapped_column(String(60), default="India")
    is_guest: Mapped[bool] = mapped_column(Boolean, default=False)  # created automatically to plan without signing up
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Place(Base):
    __tablename__ = "places"
    id: Mapped[int] = mapped_column(primary_key=True)
    city: Mapped[str] = mapped_column(String(80), index=True)
    name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(60))
    lat: Mapped[float] = mapped_column(Float)
    lng: Mapped[float] = mapped_column(Float)
    popularity: Mapped[int] = mapped_column(Integer)
    visit_mins: Mapped[int] = mapped_column(Integer)
    peak_hour: Mapped[int] = mapped_column(Integer)
    open_hour: Mapped[float] = mapped_column(Float)
    close_hour: Mapped[float] = mapped_column(Float)
    window: Mapped[str] = mapped_column(String(3), default="day")  # sun | day | nt
    tags: Mapped[str] = mapped_column(String(120), default="")
    steep: Mapped[bool] = mapped_column(Boolean, default=False)
    indoor: Mapped[bool] = mapped_column(Boolean, default=False)
    price_in: Mapped[int] = mapped_column(Integer, default=0)
    price_foreign: Mapped[int] = mapped_column(Integer, default=0)
    closed_weekday: Mapped[int] = mapped_column(Integer, default=-1)  # Python weekday, Mon=0
    queue_mins: Mapped[int] = mapped_column(Integer, default=0)
    emoji: Mapped[str] = mapped_column(String(8), default="📍")
    feel: Mapped[str] = mapped_column(Text, default="")
    tip: Mapped[str] = mapped_column(Text, default="")
    parking: Mapped[str] = mapped_column(Text, default="")
    etiquette: Mapped[str] = mapped_column(Text, default="")
    is_local: Mapped[bool] = mapped_column(Boolean, default=False)
    added_label: Mapped[str | None] = mapped_column(String(40), nullable=True)
    verified_on: Mapped[str] = mapped_column(String(10), default="")  # date the facts were confirmed on the official site
    source: Mapped[str] = mapped_column(Text, default="")             # where they were confirmed
    note: Mapped[str] = mapped_column(Text, default="")               # visitor-facing detail: extra fees, holidays
    alert: Mapped[str] = mapped_column(Text, default="")              # temporary notice
    alert_until: Mapped[str] = mapped_column(String(10), default="")  # last day the notice applies
    closed_months: Mapped[str] = mapped_column(String(40), default="")  # e.g. "2,3": usually closed every year in these months


class Trip(Base):
    __tablename__ = "trips"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    city: Mapped[str] = mapped_column(String(80))
    start_date: Mapped[date] = mapped_column(Date)
    days: Mapped[int] = mapped_column(Integer)
    who: Mapped[str] = mapped_column(String(30), default="Solo")
    pace: Mapped[int] = mapped_column(Integer, default=4)
    interests: Mapped[str] = mapped_column(String(200), default="")
    avoid_steep: Mapped[bool] = mapped_column(Boolean, default=False)
    diet: Mapped[str] = mapped_column(String(10), default="Any")
    manual_days: Mapped[str] = mapped_column(Text, default="")
    cities: Mapped[str] = mapped_column(Text, default="")
    city_days: Mapped[str] = mapped_column(Text, default="")
    share_token: Mapped[str] = mapped_column(String(64), default="")  # set while the owner shares a read-only link
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Stop(Base):
    __tablename__ = "stops"
    id: Mapped[int] = mapped_column(primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id"), index=True)
    place_id: Mapped[int] = mapped_column(ForeignKey("places.id"))
    day_index: Mapped[int] = mapped_column(Integer)
    position: Mapped[int] = mapped_column(Integer)
    is_custom: Mapped[bool] = mapped_column(Boolean, default=False)


class DayLog(Base):
    __tablename__ = "day_logs"
    __table_args__ = (UniqueConstraint("trip_id", "day_index"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id"), index=True)
    day_index: Mapped[int] = mapped_column(Integer)
    mood: Mapped[int | None] = mapped_column(Integer, nullable=True)
    note: Mapped[str] = mapped_column(Text, default="")


class PlaceLog(Base):
    __tablename__ = "place_logs"
    __table_args__ = (UniqueConstraint("trip_id", "place_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id"), index=True)
    place_id: Mapped[int] = mapped_column(ForeignKey("places.id"))
    mood: Mapped[int | None] = mapped_column(Integer, nullable=True)
    note: Mapped[str] = mapped_column(Text, default="")


class Photo(Base):
    __tablename__ = "photos"
    id: Mapped[int] = mapped_column(primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    day_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    place_id: Mapped[int | None] = mapped_column(ForeignKey("places.id"), nullable=True)
    path: Mapped[str] = mapped_column(String(300))
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Feedback(Base):
    __tablename__ = "feedback"
    id: Mapped[int] = mapped_column(primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tags: Mapped[str] = mapped_column(String(200), default="")
    text: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Flashback(Base):
    __tablename__ = "flashbacks"
    id: Mapped[int] = mapped_column(primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id"), unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    channel: Mapped[str] = mapped_column(String(10))  # email | sms
    destination: Mapped[str] = mapped_column(String(255))
    send_at: Mapped[datetime] = mapped_column(DateTime, index=True)  # UTC
    status: Mapped[str] = mapped_column(String(12), default="scheduled")  # scheduled|sent|cancelled|failed
    consent_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    error: Mapped[str] = mapped_column(String(300), default="")


class LocalTip(Base):
    __tablename__ = "local_tips"
    id: Mapped[int] = mapped_column(primary_key=True)
    place_id: Mapped[int] = mapped_column(ForeignKey("places.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    note: Mapped[str] = mapped_column(Text)
    votes: Mapped[int] = mapped_column(Integer, default=0)
    reports: Mapped[int] = mapped_column(Integer, default=0)
    hidden: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
