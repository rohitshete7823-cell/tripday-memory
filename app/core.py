"""Settings, database session, password hashing and JWT helpers."""
import hashlib, hmac, os
from datetime import datetime, timedelta, timezone
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Settings:
    def __init__(self):
        e = os.getenv
        self.secret = e("SECRET_KEY", "dev-secret-change-me")
        self.db_url = e("DATABASE_URL", "sqlite:///./tripday.db")
        self.media = e("MEDIA_DIR", "./media")
        self.base_url = e("BASE_URL", "http://localhost:8000")
        self.cors = [o for o in e("CORS_ORIGINS", "http://localhost:3000").split(",") if o]
        self.delay_days = int(e("FLASHBACK_DELAY_DAYS", "7"))
        self.scheduler = e("ENABLE_SCHEDULER", "true").lower() == "true"
        self.smtp_host = e("SMTP_HOST", "")
        self.smtp_port = int(e("SMTP_PORT", "587"))
        self.smtp_user = e("SMTP_USER", "")
        self.smtp_password = e("SMTP_PASSWORD", "")
        self.mail_from = e("MAIL_FROM", "TripDay <no-reply@example.com>")
        self.ga_id = e("GA_MEASUREMENT_ID", "").strip()  # Google Analytics 4, e.g. G-ABC123XYZ; empty = no analytics
        self.contact_email = e("CONTACT_EMAIL", "").strip()  # shown on the privacy page; empty = point to in-app feedback
        self.rate_limits = e("RATE_LIMITS", "on").lower() != "off"  # sign-up and log-in attempt limits
        self.google_verify = e("GOOGLE_VERIFY_FILE", "").strip()
        self.canonical_host = e("CANONICAL_HOST", "").strip().lower()  # e.g. tripday.co.in: other hosts redirect here  # Search Console HTML file name, e.g. google1a2b3c4d5e6f7a8b.html


settings = Settings()


class Base(DeclarativeBase):
    pass


engine = create_engine(settings.db_url, connect_args={"check_same_thread": False} if settings.db_url.startswith("sqlite") else {})
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def hash_pw(pw: str) -> str:
    salt = os.urandom(16)
    return salt.hex() + "$" + hashlib.scrypt(pw.encode(), salt=salt, n=2**14, r=8, p=1).hex()


def check_pw(pw: str, stored: str) -> bool:
    salt, h = stored.split("$")
    return hmac.compare_digest(hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex(), h)


def make_token(claims: dict, days: float) -> str:
    return jwt.encode({**claims, "exp": utcnow() + timedelta(days=days)}, settings.secret, algorithm="HS256")


def read_token(token: str, kind: str) -> dict:
    try:
        data = jwt.decode(token, settings.secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(401, "Invalid or expired token")
    if data.get("kind") != kind:
        raise HTTPException(401, "Wrong token type")
    return data


bearer = HTTPBearer(auto_error=False)


def current_user(cred: HTTPAuthorizationCredentials = Depends(bearer), db=Depends(get_db)):
    from .models import User
    if not cred:
        raise HTTPException(401, "Not authenticated")
    data = read_token(cred.credentials, "access")
    user = db.get(User, int(data["sub"]))
    if not user:
        raise HTTPException(401, "User not found")
    return user
