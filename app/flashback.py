"""Sends the 'relive your trip' message one week after a trip ends."""
import logging, os, smtplib
from datetime import datetime
from email.message import EmailMessage
from sqlalchemy.orm import Session
from .core import make_token, settings, utcnow
from .models import DayLog, Flashback, Photo, Trip, User

log = logging.getLogger("tripday.flashback")


class Mailer:
    """Sends real email when SMTP_HOST is set; otherwise appends to MEDIA_DIR/outbox.log (dev)."""

    def _outbox(self, kind, to, subject, body):
        os.makedirs(settings.media, exist_ok=True)
        with open(os.path.join(settings.media, "outbox.log"), "a", encoding="utf-8") as f:
            f.write(f"--- {kind} to {to} | {subject}\n{body}\n")

    def send_email(self, to, subject, text, html):
        if not settings.smtp_host:
            return self._outbox("EMAIL", to, subject, text)
        m = EmailMessage()
        m["From"], m["To"], m["Subject"] = settings.mail_from, to, subject
        m.set_content(text)
        m.add_alternative(html, subtype="html")
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as s:
            s.starttls()
            if settings.smtp_user:
                s.login(settings.smtp_user, settings.smtp_password)
            s.send_message(m)

    def send_sms(self, to, text):
        # Plug in Twilio, AWS SNS or similar here. Until then SMS is written to the dev outbox.
        self._outbox("SMS", to, "", text)


def photo_url(photo_id: int) -> str:
    return f"{settings.base_url}/public/photos/{make_token({'kind': 'photo', 'pid': photo_id}, 14)}"


def pick_photos(db: Session, trip_id: int, n=4):
    photos = db.query(Photo).filter(Photo.trip_id == trip_id).order_by(Photo.created_at).all()
    if len(photos) <= n:
        return photos
    step = len(photos) / n
    return [photos[int(i * step)] for i in range(n)]


def build_message(db: Session, fb: Flashback):
    trip = db.get(Trip, fb.trip_id)
    moods = [m for (m,) in db.query(DayLog.mood).filter(DayLog.trip_id == trip.id, DayLog.mood.isnot(None)).all()]
    avg = f" Your average mood score was {sum(moods) / len(moods):.1f} out of 4." if moods else ""
    unsub = f"{settings.base_url}/flashback/unsubscribe/{make_token({'kind': 'unsub', 'fid': fb.id}, 60)}"
    subject = f"One week ago: your {trip.city} trip"
    text = (f"Hi, one week ago you finished your {trip.days}-day {trip.city} trip.{avg}\n"
            f"Here are your photos:\n" + "\n".join(photo_url(p.id) for p in pick_photos(db, trip.id)) +
            f"\n\nTurn these messages off: {unsub}")
    imgs = "".join(f'<img src="{photo_url(p.id)}" width="280" style="border-radius:12px;margin:4px" alt="Trip photo">' for p in pick_photos(db, trip.id))
    html = (f"<p>Hi, one week ago you finished your {trip.days}-day {trip.city} trip.{avg}</p>{imgs or '<p>No photos were added.</p>'}"
            f'<p style="color:#666;font-size:12px">You asked us to send this. <a href="{unsub}">Turn these messages off</a>.</p>')
    return subject, text, html


def run_due(db: Session, mailer: Mailer, now: datetime | None = None) -> int:
    now = now or utcnow()
    due = db.query(Flashback).filter(Flashback.status == "scheduled", Flashback.send_at <= now).all()
    sent = 0
    for fb in due:
        try:
            subject, text, html = build_message(db, fb)
            if fb.channel == "email":
                mailer.send_email(fb.destination, subject, text, html)
            else:
                mailer.send_sms(fb.destination, text[:600])
            fb.status, fb.sent_at, fb.error = "sent", now, ""
            sent += 1
        except Exception as e:  # keep the loop alive; retry is manual
            log.exception("flashback %s failed", fb.id)
            fb.status, fb.error = "failed", str(e)[:290]
        db.commit()
    return sent
