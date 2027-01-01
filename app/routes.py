import io, os, re, secrets, shutil, time as clock, uuid
from collections import defaultdict, deque
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from PIL import Image, ImageOps
from sqlalchemy import func
from sqlalchemy.orm import Session
from . import data, planner
from .core import check_pw, current_user, get_db, hash_pw, make_token, read_token, settings, utcnow
from .models import DayLog, Feedback, Flashback, LocalTip, Photo, Place, PlaceLog, Stop, Trip, User
from .schemas import (AddStopIn, ClaimIn, Credentials, FeedbackIn, FlashbackIn, LogIn, OptimizeIn, PHONE, EMAIL, ReorderIn, TipIn, TripIn)

router = APIRouter()
MAX_UPLOAD, MAX_PHOTOS = 10 * 1024 * 1024, 300


# ---------- helpers ----------
def own_trip(db: Session, user: User, tid: int) -> Trip:
    t = db.get(Trip, tid)
    if not t or t.user_id != user.id:
        raise HTTPException(404, "Trip not found")
    return t


def brief(p: Place) -> dict:
    return {"id": p.id, "city": p.city, "name": p.name, "category": p.category, "emoji": p.emoji, "lat": p.lat, "lng": p.lng, "window": p.window,
            "visit_mins": p.visit_mins, "open_hour": p.open_hour, "close_hour": p.close_hour, "tags": p.tags.split(",") if p.tags else []}


def trip_cities(trip): return [c for c in trip.cities.split(",") if c] or [trip.city]


def segments(trip):
    cities, ds = trip_cities(trip), [int(x) for x in trip.city_days.split(",") if x]
    if len(ds) != len(cities): ds = [trip.days] + [0] * (len(cities) - 1)
    out, start = [], 0
    for c, n in zip(cities, ds):
        out.append({"city": c, "start_day": start, "days": n}); start += n
    return out


def city_of_day(segs, d): return next((s["city"] for s in segs if s["start_day"] <= d < s["start_day"] + s["days"]), segs[-1]["city"])


def transfer(db, a, b):
    """Road distance and time between two cities (sample table, else a straight-line estimate)."""
    known = data.TRANSFERS.get((a, b)) or data.TRANSFERS.get((b, a))
    if known:
        k, hrs, how = known
    else:
        ctr = lambda c: (lambda rows: type("P", (), {"lat": sum(r.lat for r in rows) / len(rows), "lng": sum(r.lng for r in rows) / len(rows)}))(db.query(Place).filter(Place.city == c).all())
        k = round(planner.km(ctr(a), ctr(b)) * 1.3); hrs, how = round(k / 55 * 2) / 2, "Car, bus or train"
    return {"from": a, "to": b, "km": k, "hours": hrs, "options": how, "sample": True}


def stops_by_day(db, trip):
    rows = (db.query(Stop, Place).join(Place, Stop.place_id == Place.id).filter(Stop.trip_id == trip.id)
            .order_by(Stop.day_index, Stop.position).all())
    days = {i: [] for i in range(trip.days)}
    for s, p in rows:
        days.setdefault(s.day_index, []).append((s, p))
    return days


def is_manual(trip, d): return str(d) in trip.manual_days.split(",")


def set_manual(trip, d):
    s = set(filter(None, trip.manual_days.split(","))) | {str(d)}
    trip.manual_days = ",".join(sorted(s))


def day_date(trip, d): return trip.start_date + timedelta(days=d)


def trip_view(db, trip, mode="auto", buffer=15, rain=False):
    segs, transfers, arrive = segments(trip), [], {}
    for i in range(1, len(segs)):
        t = transfer(db, segs[i - 1]["city"], segs[i]["city"]); t["day_index"] = segs[i]["start_day"]; transfers.append(t)
        arrive[t["day_index"]] = 480 + round(t["hours"] * 60) + 60  # leave at 8, travel, then an hour to settle in
    out = []
    for d, pairs in stops_by_day(db, trip).items():
        smap = {p.id: s for s, p in pairs}
        sched = planner.schedule([p for _, p in pairs], is_manual(trip, d), buffer, mode, rain, earliest=arrive.get(d, 0))
        dt, wd, items = day_date(trip, d), day_date(trip, d).weekday(), []
        for p, arr, lg in sched:
            c = planner.crowd(p, (arr // 60) % 24)
            warn = (["closed_this_day"] if p.closed_weekday == wd else []) + (["closed_this_season"] if str(dt.month) in p.closed_months.split(",") else []) \
                + (["long_queue"] if p.queue_mins >= 20 else [])
            items.append({"stop_id": smap[p.id].id, "place": brief(p), "arrive": planner.hhmm(arr), "arrive_min": arr,
                          "leave": planner.hhmm(arr + p.visit_mins), "crowd": c, "crowd_label": "very busy" if c > 70 else "busy" if c > 45 else "quiet",
                          "warnings": warn, "travel_from_previous": lg, "queue_mins": p.queue_mins})
        out.append({"day_index": d, "date": dt.isoformat(), "weekday": dt.strftime("%A"), "city": city_of_day(segs, d), "manual": is_manual(trip, d),
                    "earliest_min": arrive.get(d, 0), "transfer": next((t for t in transfers if t["day_index"] == d), None), "stops": items,
                    "total_km": round(planner.route_len([p for p, _, _ in sched]), 2)})
    return {"id": trip.id, "city": trip.city, "start_date": trip.start_date.isoformat(), "cities": segs, "transfers": transfers, "days": out,
            "shared": bool(trip.share_token)}


# ---------- auth & account ----------
_hits: dict = defaultdict(deque)


def limit(key: str, most: int, per_seconds: int):
    """Simple in-memory attempt limit (the app runs as one instance). Raises 429 when exceeded."""
    if not settings.rate_limits:
        return
    now, q = clock.monotonic(), _hits[key]
    while q and now - q[0] > per_seconds:
        q.popleft()
    if len(q) >= most:
        raise HTTPException(429, f"Too many attempts. Please try again in {max(1, round((per_seconds - (now - q[0])) / 60))} minutes.")
    q.append(now)


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.post("/auth/register", status_code=201, tags=["auth"])
def register(body: Credentials, request: Request, db: Session = Depends(get_db)):
    limit("reg:" + client_ip(request), 5, 3600)  # 5 new accounts per hour from one address
    if db.query(User).filter(User.email == body.email).first():
        raise HTTPException(409, "Email already registered")
    u = User(email=body.email, password_hash=hash_pw(body.password), home_country=body.home_country)
    db.add(u); db.commit()
    return {"access_token": make_token({"sub": str(u.id), "kind": "access"}, 7), "token_type": "bearer"}


@router.post("/auth/login", tags=["auth"])
def login(body: Credentials, request: Request, db: Session = Depends(get_db)):
    limit("login:" + client_ip(request), 20, 900)  # per address
    limit("login:" + body.email.lower(), 10, 900)  # per account, against password guessing
    u = db.query(User).filter(User.email == body.email).first()
    if not u or not check_pw(body.password, u.password_hash):
        raise HTTPException(401, "Wrong email or password")
    return {"access_token": make_token({"sub": str(u.id), "kind": "access"}, 7), "token_type": "bearer"}


GUEST_DAYS = 30  # guest accounts and their trips are deleted this many days after they were created


@router.post("/auth/guest", status_code=201, tags=["auth"])
def guest(request: Request, db: Session = Depends(get_db)):
    """Start planning without signing up. The guest can later turn into a full account with /auth/upgrade."""
    limit("guest:" + client_ip(request), 20, 3600)
    u = User(email=f"guest-{secrets.token_hex(8)}@guest.tripday.invalid", password_hash=hash_pw(secrets.token_urlsafe(24)), is_guest=True)
    db.add(u); db.commit()
    return {"access_token": make_token({"sub": str(u.id), "kind": "access"}, GUEST_DAYS), "token_type": "bearer", "guest": True}


@router.post("/auth/upgrade", tags=["auth"])
def upgrade(body: Credentials, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Turn the current guest into a full account, keeping every trip, photo and note."""
    limit("reg:" + client_ip(request), 5, 3600)
    if not user.is_guest:
        raise HTTPException(400, "This account is already registered")
    if db.query(User).filter(User.email == body.email).first():
        raise HTTPException(409, "Email already registered. Log in instead and your guest trips will move to that account.")
    user.email, user.password_hash, user.home_country, user.is_guest = body.email, hash_pw(body.password), body.home_country, False
    db.commit()
    return {"access_token": make_token({"sub": str(user.id), "kind": "access"}, 7), "token_type": "bearer"}


@router.post("/auth/claim", tags=["auth"])
def claim(body: ClaimIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """After logging in, move the trips made as a guest on this device into the signed-in account."""
    try:
        gid = int(read_token(body.guest_token, "access")["sub"])
    except HTTPException:
        return {"moved": 0}
    g = db.get(User, gid)
    if not g or not g.is_guest or g.id == user.id:
        return {"moved": 0}
    trips = db.query(Trip).filter(Trip.user_id == g.id).all()
    old_dir, new_dir = os.path.join(settings.media, str(g.id)), os.path.join(settings.media, str(user.id))
    for t in trips:
        t.user_id = user.id
        src = os.path.join(old_dir, str(t.id))
        if os.path.isdir(src):
            os.makedirs(new_dir, exist_ok=True); shutil.move(src, os.path.join(new_dir, str(t.id)))
    for ph in db.query(Photo).filter(Photo.user_id == g.id):
        ph.user_id = user.id; ph.path = ph.path.replace(old_dir, new_dir, 1)
    for M in (Feedback, Flashback, LocalTip):
        db.query(M).filter(M.user_id == g.id).update({M.user_id: user.id}, synchronize_session=False)
    db.flush(); db.delete(g); db.commit()
    shutil.rmtree(old_dir, ignore_errors=True)
    return {"moved": len(trips)}


def purge_guests(db: Session, days: int = GUEST_DAYS) -> int:
    """Delete guest accounts (and their trips and photos) older than `days`. Returns how many were removed."""
    old = db.query(User).filter(User.is_guest.is_(True), User.created_at < utcnow() - timedelta(days=days)).all()
    for u in old:
        erase_user(db, u)
    return len(old)


@router.get("/me", tags=["account"])
def me(user: User = Depends(current_user)):
    return {"id": user.id, "email": "" if user.is_guest else user.email, "home_country": user.home_country, "guest": bool(user.is_guest)}


@router.get("/me/export", tags=["account"])
def export(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """GDPR-style data export (photo files are listed, not inlined)."""
    trips = db.query(Trip).filter(Trip.user_id == user.id).all()
    return {"user": me(user), "trips": [{"trip": {"id": t.id, "city": t.city, "start_date": t.start_date.isoformat(), "days": t.days},
            "itinerary": trip_view(db, t)["days"],
            "photos": [p.id for p in db.query(Photo).filter(Photo.trip_id == t.id)],
            "day_logs": [{"day": l.day_index, "mood": l.mood, "note": l.note} for l in db.query(DayLog).filter(DayLog.trip_id == t.id)],
            "feedback": [{"rating": f.rating, "tags": f.tags, "text": f.text} for f in db.query(Feedback).filter(Feedback.trip_id == t.id)]} for t in trips]}


@router.delete("/me", status_code=204, tags=["account"])
def delete_account(user: User = Depends(current_user), db: Session = Depends(get_db)):
    erase_user(db, user)


def erase_user(db: Session, user: User):
    """Remove an account with all its trips, photos, notes, feedback and tips."""
    ids = [t.id for t in db.query(Trip).filter(Trip.user_id == user.id)]
    for M in (Stop, DayLog, PlaceLog, Photo, Feedback, Flashback):
        if ids:
            db.query(M).filter(M.trip_id.in_(ids)).delete(synchronize_session=False)
    db.query(LocalTip).filter(LocalTip.user_id == user.id).delete()
    db.query(Trip).filter(Trip.user_id == user.id).delete()
    db.delete(user); db.commit()
    shutil.rmtree(os.path.join(settings.media, str(user.id)), ignore_errors=True)


# ---------- places & tips ----------
def place_dict(p: Place) -> dict:
    return brief(p) | {"popularity": p.popularity, "hidden_gem": p.is_local, "new": p.added_label, "steep": p.steep, "indoor": p.indoor,
            "peak_hour": p.peak_hour, "feel": p.feel, "tip": p.tip, "parking": p.parking, "etiquette": p.etiquette, "queue_mins": p.queue_mins,
            "prices": {"indian": p.price_in, "foreign": p.price_foreign, "currency": "INR", "sample": True},
            "closed_weekday": p.closed_weekday if p.closed_weekday >= 0 else None, "best_hour": planner.best_hour(p),
            "verified": {"on": p.verified_on, "source": p.source} if p.verified_on else None, "note": p.note or "", "alert": active_alert(p),
            "closed_months": [int(m) for m in p.closed_months.split(",") if m]}


def active_alert(p) -> str:
    """A temporary notice, only while it still applies (India time)."""
    if not p.alert or not p.alert_until:
        return ""
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
    return p.alert if today <= p.alert_until else ""


@router.get("/places", tags=["places"])
def places(city: str | None = None, tag: str | None = None, q: str | None = None, full: bool = False, db: Session = Depends(get_db)):
    """All cities unless `city` is given. `full=true` returns every field the app needs, so the page can sync in one call."""
    rows = db.query(Place).filter(Place.city == city).all() if city else db.query(Place).all()
    rows = [p for p in rows if (not tag or tag in p.tags.split(",")) and (not q or q.lower() in p.name.lower())]
    return [place_dict(p) if full else brief(p) | {"popularity": p.popularity, "hidden_gem": p.is_local, "new": p.added_label} for p in rows]


@router.get("/places/{pid}", tags=["places"])
def place(pid: int, db: Session = Depends(get_db)):
    p = db.get(Place, pid)
    if not p:
        raise HTTPException(404, "Place not found")
    return place_dict(p) | {"crowd_by_hour": {h: planner.crowd(p, h) for h in range(4, 24)}}


@router.get("/places/{pid}/tips", tags=["places"])
def tips(pid: int, db: Session = Depends(get_db)):
    return [{"id": t.id, "note": t.note, "votes": t.votes, "created": t.created_at.date().isoformat()}
            for t in db.query(LocalTip).filter(LocalTip.place_id == pid, LocalTip.hidden.is_(False)).order_by(LocalTip.votes.desc())]


@router.post("/places/{pid}/tips", status_code=201, tags=["places"])
def add_tip(pid: int, body: TipIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not db.get(Place, pid):
        raise HTTPException(404, "Place not found")
    t = LocalTip(place_id=pid, user_id=user.id, note=body.note.strip()); db.add(t); db.commit()
    return {"id": t.id}


@router.post("/tips/{tid}/vote", tags=["places"])
def vote(tid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    t = db.get(LocalTip, tid)
    if not t: raise HTTPException(404, "Tip not found")
    t.votes += 1; db.commit(); return {"votes": t.votes}


@router.post("/tips/{tid}/report", tags=["places"])
def report(tid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    t = db.get(LocalTip, tid)
    if not t: raise HTTPException(404, "Tip not found")
    t.reports += 1
    t.hidden = t.reports >= 3  # auto-hide pending moderator review
    db.commit(); return {"reported": True}


# ---------- trips ----------
@router.post("/trips", status_code=201, tags=["trips"])
def create_trip(body: TripIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    cities = body.cities or [body.city]
    if len(set(cities)) != len(cities): raise HTTPException(400, "Each city can be chosen once")
    pools = {c: db.query(Place).filter(Place.city == c).all() for c in cities}
    # leave out places usually closed in the trip's months (they can still be added by hand, with a warning)
    months = {str((body.start_date + timedelta(days=i)).month) for i in range(body.days)}
    open_pools = {c: [pl for pl in rows if not months & set(pl.closed_months.split(",")) - {""}] for c, rows in pools.items()}
    pools = {c: open_pools[c] or rows for c, rows in pools.items()}
    missing = [c for c, rows in pools.items() if not rows]
    if missing: raise HTTPException(404, f"City not supported yet: {', '.join(missing)}")
    if body.days < len(cities): raise HTTPException(400, "Plan at least one day in each city")
    days_each = body.city_days or planner.split_days(body.days, [len(pools[c]) for c in cities])
    if len(days_each) != len(cities) or any(n < 1 for n in days_each) or sum(days_each) != body.days:
        raise HTTPException(400, "city_days must give each city at least one day and add up to days")
    label = cities[0] if len(cities) == 1 else " · ".join(cities)
    trip = Trip(user_id=user.id, city=label[:80], cities=",".join(cities), city_days=",".join(map(str, days_each)), start_date=body.start_date,
                days=body.days, who=body.who, pace=body.pace, interests=",".join(body.interests), avoid_steep=body.avoid_steep, diet=body.diet)
    db.add(trip); db.flush(); start = 0
    for i, c in enumerate(cities):
        # same arrival time trip_view uses: leave at 8, travel, then an hour to settle in
        arrive = 480 + round(transfer(db, cities[i - 1], c)["hours"] * 60) + 60 if i > 0 else 0
        for d, day in enumerate(planner.pick_places(pools[c], days_each[i], body.pace, body.interests, body.avoid_steep, body.who, arrival=i > 0)):
            for pos, p in enumerate(planner.fit_day(day, arrive if d == 0 else 0)):
                db.add(Stop(trip_id=trip.id, place_id=p.id, day_index=start + d, position=pos))
        start += days_each[i]
    db.commit()
    return trip_view(db, trip)


@router.get("/trips", tags=["trips"])
def list_trips(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [{"id": t.id, "city": t.city, "start_date": t.start_date.isoformat(), "days": t.days}
            for t in db.query(Trip).filter(Trip.user_id == user.id).order_by(Trip.start_date.desc())]


@router.get("/trips/{tid}", tags=["trips"])
def get_trip(tid: int, mode: str = Query("auto", pattern="^(auto|cab|walk)$"), buffer: int = Query(15, ge=0, le=60), rain: bool = False,
             user: User = Depends(current_user), db: Session = Depends(get_db)):
    return trip_view(db, own_trip(db, user, tid), mode, buffer, rain)


@router.delete("/trips/{tid}", status_code=204, tags=["trips"])
def delete_trip(tid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    t = own_trip(db, user, tid)
    for M in (Stop, DayLog, PlaceLog, Photo, Feedback, Flashback):
        db.query(M).filter(M.trip_id == t.id).delete()
    db.delete(t); db.commit()
    shutil.rmtree(os.path.join(settings.media, str(user.id), str(tid)), ignore_errors=True)


@router.post("/trips/{tid}/share", tags=["trips"])
def share_trip(tid: int, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Turn on a read-only link to this plan (itinerary only: no notes, photos or email)."""
    trip = own_trip(db, user, tid)
    if not trip.share_token:
        trip.share_token = secrets.token_urlsafe(16); db.commit()
    return {"url": str(request.base_url).rstrip("/") + "/shared/" + trip.share_token}


@router.delete("/trips/{tid}/share", status_code=204, tags=["trips"])
def unshare_trip(tid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    trip = own_trip(db, user, tid)
    trip.share_token = ""; db.commit()


@router.post("/trips/{tid}/optimize", tags=["trips"])
def optimize(tid: int, body: OptimizeIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    trip = own_trip(db, user, tid)
    pairs = stops_by_day(db, trip).get(body.day_index)
    if not pairs: raise HTTPException(404, "Day not found")
    by_pid = {p.id: (s, p) for s, p in pairs}
    if body.start_place_id not in by_pid or body.end_place_id not in by_pid:
        raise HTTPException(400, "Start and end must be stops on this day")
    if body.start_place_id == body.end_place_id and len(pairs) > 1:
        raise HTTPException(400, "Choose different start and end points")
    cur = [pl for _, pl in pairs]  # stored order
    cur_sched = [p for p, _, _ in planner.schedule(cur, is_manual(trip, body.day_index))]
    best = planner.optimise(cur_sched, by_pid[body.start_place_id][1], by_pid[body.end_place_id][1])
    before, after = planner.route_len(cur_sched), planner.route_len(best)
    prev_ids = [by_pid[p.id][0].id for p in cur_sched]
    for i, p in enumerate(best):
        by_pid[p.id][0].position = i
    set_manual(trip, body.day_index); db.commit()
    return {"before_km": round(before, 2), "after_km": round(after, 2), "shorter": after < before - 0.05,
            "previous_stop_ids": prev_ids, "revert_with": "POST /trips/{id}/reorder", "trip": trip_view(db, trip)}


@router.post("/trips/{tid}/reorder", tags=["trips"])
def reorder(tid: int, body: ReorderIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    trip = own_trip(db, user, tid)
    stops = {s.id: s for s, _ in stops_by_day(db, trip).get(body.day_index, [])}
    if set(body.stop_ids) != set(stops) or len(body.stop_ids) != len(stops):
        raise HTTPException(400, "stop_ids must list every stop of that day exactly once")
    for i, sid in enumerate(body.stop_ids):
        stops[sid].position = i
    set_manual(trip, body.day_index); db.commit()
    return trip_view(db, trip)


@router.post("/trips/{tid}/stops", status_code=201, tags=["trips"])
def add_stop(tid: int, body: AddStopIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    trip, p = own_trip(db, user, tid), db.get(Place, body.place_id)
    if not p: raise HTTPException(404, "Place not found")
    days = stops_by_day(db, trip)
    if any(pl.id == p.id for pairs in days.values() for _, pl in pairs):
        raise HTTPException(409, "Place is already in this trip")
    d = body.day_index
    if d is None:
        d = min(range(trip.days), key=lambda i: min([planner.km(pl, p) for _, pl in days[i]] or [1e9]))
    if not 0 <= d < trip.days: raise HTTPException(400, "day_index out of range")
    day = [pl for _, pl in days[d]] + [p]
    db.add(Stop(trip_id=trip.id, place_id=p.id, day_index=d, position=len(day) - 1, is_custom=True)); db.flush()
    if not is_manual(trip, d):  # keep the day geographically tidy unless the user has ordered it
        ids = {pl.id: i for i, pl in enumerate(planner.order(day))}
        for s in db.query(Stop).filter(Stop.trip_id == trip.id, Stop.day_index == d):
            s.position = ids[s.place_id]
    db.commit()
    return trip_view(db, trip)


@router.delete("/trips/{tid}/stops/{sid}", tags=["trips"])
def remove_stop(tid: int, sid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    trip = own_trip(db, user, tid)
    s = db.get(Stop, sid)
    if not s or s.trip_id != trip.id: raise HTTPException(404, "Stop not found")
    if db.query(Stop).filter(Stop.trip_id == trip.id, Stop.day_index == s.day_index).count() <= 1:
        raise HTTPException(400, "Keep at least one stop each day")
    db.delete(s); db.commit()
    return trip_view(db, trip)


@router.get("/trips/{tid}/explore", tags=["trips"])
def explore(tid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    trip = own_trip(db, user, tid)
    used = {p.id for pairs in stops_by_day(db, trip).values() for _, p in pairs}
    return [brief(p) | {"hidden_gem": p.is_local, "new": p.added_label, "feel": p.feel}
            for p in db.query(Place).filter(Place.city.in_(trip_cities(trip))) if p.id not in used]


@router.get("/trips/{tid}/costs", tags=["trips"])
def costs(tid: int, visitor: str = Query("indian", pattern="^(indian|foreign)$"), mode: str = Query("auto", pattern="^(auto|cab|walk)$"),
          budget: int | None = Query(None, ge=0), user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Optional budget view. Prices are sample data in INR."""
    trip, out, total = own_trip(db, user, tid), [], 0
    for d, pairs in stops_by_day(db, trip).items():
        c = planner.day_costs(planner.schedule([p for _, p in pairs], is_manual(trip, d), mode=mode), visitor == "foreign")
        total += c["total"]
        out.append({"day_index": d, **c, **({"over_budget": c["total"] > budget} if budget is not None else {})})
    return {"currency": "INR", "sample_prices": True, "days": out, "trip_total": total}


@router.get("/trips/{tid}/briefing", tags=["trips"])
def briefing(tid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Weather and season, best day, and local events for each day, using that day's city (sample climate data)."""
    trip, days, segs = own_trip(db, user, tid), [], None
    segs = segments(trip)
    for d in range(trip.days):
        dt, city = day_date(trip, d), city_of_day(segs, d)
        hi, lo, kind, score, note = data.climate_for(city, dt.month); key = dt.month * 100 + dt.day
        days.append({"day_index": d, "city": city, "date": dt.isoformat(), "weekday": dt.strftime("%A"), "high_c": hi, "low_c": lo, "kind": kind, "note": note,
                     "season": "in season" if score >= 4 else "shoulder season" if score == 3 else "off season", "tip": data.WEATHER_TIPS[kind],
                     "strip": [x[3] for x in data.CLIMATE.get(city, data.CLIMATE["Jaipur"])], "best_months": data.BEST_MONTHS.get(city, ""),
                     "quiet_weekday": 1 <= dt.weekday() <= 3, "events": [{"name": n, "text": t} for n, t in data.events_for(city, key)]})
    return {"days": days, "sample_data": True}


@router.get("/trips/{tid}/logs", tags=["diary"])
def logs(tid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    own_trip(db, user, tid)
    return {"days": [{"day_index": l.day_index, "mood": l.mood, "note": l.note} for l in db.query(DayLog).filter(DayLog.trip_id == tid)],
            "places": [{"place_id": l.place_id, "mood": l.mood, "note": l.note} for l in db.query(PlaceLog).filter(PlaceLog.trip_id == tid)]}


@router.put("/trips/{tid}/days/{d}/log", tags=["diary"])
def day_log(tid: int, d: int, body: LogIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    trip = own_trip(db, user, tid)
    if not 0 <= d < trip.days: raise HTTPException(400, "day out of range")
    row = db.query(DayLog).filter(DayLog.trip_id == tid, DayLog.day_index == d).first() or DayLog(trip_id=tid, day_index=d)
    row.mood, row.note = body.mood, body.note
    db.add(row); db.commit(); return {"day_index": d, "mood": row.mood, "note": row.note}


@router.put("/trips/{tid}/places/{pid}/log", tags=["diary"])
def place_log(tid: int, pid: int, body: LogIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    own_trip(db, user, tid)
    if not db.get(Place, pid): raise HTTPException(404, "Place not found")
    row = db.query(PlaceLog).filter(PlaceLog.trip_id == tid, PlaceLog.place_id == pid).first() or PlaceLog(trip_id=tid, place_id=pid)
    row.mood, row.note = body.mood, body.note
    db.add(row); db.commit(); return {"place_id": pid, "mood": row.mood, "note": row.note}


# ---------- photos ----------
@router.post("/trips/{tid}/photos", status_code=201, tags=["photos"])
async def upload_photo(tid: int, file: UploadFile = File(...), day_index: int | None = Form(None), place_id: int | None = Form(None),
                       user: User = Depends(current_user), db: Session = Depends(get_db)):
    trip = own_trip(db, user, tid)
    if day_index is not None and not 0 <= day_index < trip.days: raise HTTPException(400, "day_index out of range")
    if db.query(Photo).filter(Photo.trip_id == tid).count() >= MAX_PHOTOS: raise HTTPException(400, "Photo limit reached for this trip")
    raw = await file.read()
    if len(raw) > MAX_UPLOAD: raise HTTPException(413, "Photo is larger than 10 MB")
    try:
        img = Image.open(io.BytesIO(raw)); fmt = img.format; img.load()
    except Exception:
        raise HTTPException(400, "That file is not a valid image")
    if fmt not in ("JPEG", "PNG", "WEBP"): raise HTTPException(415, "Use a JPEG, PNG or WEBP image")
    img = ImageOps.exif_transpose(img).convert("RGB"); img.thumbnail((1600, 1600))
    folder = os.path.join(settings.media, str(user.id), str(tid)); os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, uuid.uuid4().hex + ".jpg")
    img.save(path, "JPEG", quality=82)  # re-encoding drops EXIF metadata such as GPS position
    ph = Photo(trip_id=tid, user_id=user.id, day_index=day_index, place_id=place_id, path=path, width=img.width, height=img.height)
    db.add(ph); db.commit()
    return {"id": ph.id, "day_index": day_index, "place_id": place_id, "width": ph.width, "height": ph.height}


@router.get("/trips/{tid}/photos", tags=["photos"])
def list_photos(tid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    own_trip(db, user, tid)
    return [{"id": p.id, "day_index": p.day_index, "place_id": p.place_id,
             "url": f"/public/photos/{make_token({'kind': 'photo', 'pid': p.id}, 1 / 24)}"}
            for p in db.query(Photo).filter(Photo.trip_id == tid).order_by(Photo.created_at)]


@router.get("/public/photos/{token}", tags=["photos"], include_in_schema=False)
def public_photo(token: str, db: Session = Depends(get_db)):
    p = db.get(Photo, read_token(token, "photo")["pid"])
    if not p or not os.path.exists(p.path): raise HTTPException(404, "Photo not found")
    return FileResponse(p.path, media_type="image/jpeg")


@router.delete("/photos/{pid}", status_code=204, tags=["photos"])
def delete_photo(pid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    p = db.get(Photo, pid)
    if not p or p.user_id != user.id: raise HTTPException(404, "Photo not found")
    try: os.remove(p.path)
    except OSError: pass
    db.delete(p); db.commit()


# ---------- recap, feedback, flashback ----------
@router.get("/trips/{tid}/recap", tags=["recap"])
def recap(tid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    trip = own_trip(db, user, tid)
    segs = segments(trip)
    days_pairs = stops_by_day(db, trip)
    dlogs = {l.day_index: l for l in db.query(DayLog).filter(DayLog.trip_id == tid)}
    plogs = {l.place_id: l for l in db.query(PlaceLog).filter(PlaceLog.trip_id == tid)}
    pcount = dict(db.query(Photo.day_index, func.count()).filter(Photo.trip_id == tid).group_by(Photo.day_index).all())
    used = {p.id for pairs in days_pairs.values() for _, p in pairs}
    unused = [p for p in db.query(Place).filter(Place.city.in_(trip_cities(trip))) if p.id not in used]
    loved = {pid for pid, l in plogs.items() if (l.mood or 0) >= 3}
    moods = [l.mood for l in list(dlogs.values()) + list(plogs.values()) if l.mood]
    scheds = {d: planner.schedule([p for _, p in pairs], is_manual(trip, d)) for d, pairs in days_pairs.items()}
    out_days = []
    for d in range(trip.days):
        nxt = None
        if d + 1 < trip.days:
            dt = day_date(trip, d + 1); ncity = city_of_day(segs, d + 1); kind = data.climate_for(ncity, dt.month)[2]; key = dt.month * 100 + dt.day
            nxt = {"places": [p for p, _, _ in scheds[d + 1]], "weekday": dt.weekday(), "kind": kind,
                   "events": data.events_for(ncity, key)}
        sug = planner.day_suggestions(scheds[d], nxt, {"mood": dlogs[d].mood if d in dlogs else None, "photo_count": pcount.get(d, 0), "loved": loved, "unused": unused})
        if nxt is None:
            tags = {t for pid in loved for t in db.get(Place, pid).tags.split(",")}
            sug += [f"For your next trip, try {data.NEXT_TRIP[t]}." for t in sorted(tags) if t in data.NEXT_TRIP][:2]
        out_days.append({"day_index": d, "mood": dlogs[d].mood if d in dlogs else None, "note": dlogs[d].note if d in dlogs else "",
                         "photos": pcount.get(d, 0), "places": [p.name for p, _, _ in scheds[d]], "suggestions": sug})
    best = max(((l.mood, pid) for pid, l in plogs.items() if l.mood), default=None)
    return {"days": out_days, "photos_total": sum(pcount.values()), "happiness": round(sum(moods) / len(moods), 2) if moods else None,
            "ratings": len(moods), "best_moment": db.get(Place, best[1]).name if best else None,
            "km_between_stops": round(sum(planner.route_len([p for p, _, _ in s]) for s in scheds.values()), 1),
            "places_to_skip_or_retime": [{"name": db.get(Place, pid).name, "try_hour": planner.best_hour(db.get(Place, pid))} for pid, l in plogs.items() if l.mood == 1]}


@router.post("/trips/{tid}/feedback", status_code=201, tags=["recap"])
def feedback(tid: int, body: FeedbackIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    own_trip(db, user, tid)
    if body.rating is None and not body.text.strip(): raise HTTPException(400, "Add a rating or a few words")
    db.add(Feedback(trip_id=tid, user_id=user.id, rating=body.rating, tags=",".join(body.tags[:7]), text=body.text.strip())); db.commit()
    return {"saved": True}


def mask(dest, ch):
    return dest[0] + "***" + dest[dest.index("@"):] if ch == "email" else "•" * (len(dest) - 3) + dest[-3:]


def fb_view(fb):
    return {"status": fb.status, "channel": fb.channel, "destination": mask(fb.destination, fb.channel), "send_at_utc": fb.send_at.isoformat() + "Z", "error": fb.error or None}


@router.post("/trips/{tid}/flashback", status_code=201, tags=["recap"])
def schedule_flashback(tid: int, body: FlashbackIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    trip = own_trip(db, user, tid)
    if not body.consent: raise HTTPException(400, "Consent is required to send your photos")
    ok = EMAIL.match(body.destination) if body.channel == "email" else PHONE.match(body.destination)
    if not ok: raise HTTPException(400, "Enter a valid email address" if body.channel == "email" else "Enter a valid mobile number")
    try: tz = ZoneInfo(body.timezone)
    except ZoneInfoNotFoundError: raise HTTPException(400, "Unknown timezone")
    local = datetime.combine(trip.start_date + timedelta(days=trip.days - 1 + settings.delay_days), time(9, 0), tzinfo=tz)
    send_at = local.astimezone(timezone.utc).replace(tzinfo=None)
    fb = db.query(Flashback).filter(Flashback.trip_id == tid).first()
    if fb and fb.status == "sent": raise HTTPException(409, "This flashback was already sent")
    fb = fb or Flashback(trip_id=tid, user_id=user.id, channel=body.channel, destination=body.destination, send_at=send_at)
    fb.channel, fb.destination, fb.send_at, fb.status, fb.error, fb.consent_at = body.channel, body.destination, send_at, "scheduled", "", utcnow()
    db.add(fb); db.commit()
    return fb_view(fb)


@router.get("/trips/{tid}/flashback", tags=["recap"])
def get_flashback(tid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    own_trip(db, user, tid)
    fb = db.query(Flashback).filter(Flashback.trip_id == tid).first()
    if not fb: raise HTTPException(404, "No flashback scheduled")
    return fb_view(fb)


@router.delete("/trips/{tid}/flashback", status_code=204, tags=["recap"])
def cancel_flashback(tid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    own_trip(db, user, tid)
    fb = db.query(Flashback).filter(Flashback.trip_id == tid).first()
    if fb and fb.status == "scheduled": fb.status = "cancelled"; db.commit()


@router.get("/flashback/unsubscribe/{token}", response_class=HTMLResponse, tags=["recap"], include_in_schema=False)
def unsubscribe(token: str, db: Session = Depends(get_db)):
    fb = db.get(Flashback, read_token(token, "unsub")["fid"])
    if fb and fb.status == "scheduled": fb.status = "cancelled"; db.commit()
    return "<h3>You are unsubscribed.</h3><p>We will not send this trip flashback.</p>"


# ---------- destinations ----------
@router.get("/destinations", tags=["destinations"])
def destinations(db: Session = Depends(get_db)):
    counts = dict(db.query(Place.city, func.count()).group_by(Place.city).all())
    return {"states": {st: [{"name": c, "places": counts[c]} for c in cs if counts.get(c)] for st, cs in data.STATES.items()},
            "transfers": [{"from": a, "to": b, "km": v[0], "hours": v[1], "options": v[2]} for (a, b), v in data.TRANSFERS.items()], "food": data.STATE_FOOD, "sample": True}


@router.get("/destinations/route", tags=["destinations"])
def city_route(cities: str, start: str | None = None, db: Session = Depends(get_db)):
    """Best order to visit 2 to 5 cities, by total road distance."""
    names = list(dict.fromkeys(c for c in cities.split(",") if c))
    if not 2 <= len(names) <= 5: raise HTTPException(400, "Give 2 to 5 different cities")
    if start and start not in names: raise HTTPException(400, "start must be one of the cities")
    known = {c for (c,) in db.query(Place.city).distinct()}
    if set(names) - known: raise HTTPException(404, "Unknown city")
    order = planner.best_city_order(names, lambda a, b: transfer(db, a, b)["km"], start)
    legs = [transfer(db, order[i - 1], order[i]) for i in range(1, len(order))]
    return {"order": order, "legs": legs, "total_km": sum(l["km"] for l in legs), "sample": True}


# ---------- safety ----------
@router.get("/safety", tags=["safety"])
def safety(home_country: str = "India", lat: float | None = None, lng: float | None = None):
    S, near = data.SAFETY, None
    if lat is not None and lng is not None:
        pt = type("Pt", (), {"lat": lat, "lng": lng})
        nearest = lambda rows: min(rows, key=lambda r: planner.km(pt, type("R", (), {"lat": r[1], "lng": r[2]})))
        h, p = nearest(S["hospitals"]), nearest(S["police"])
        near = {"hospital": {"name": h[0], "km": round(planner.km(pt, type("R", (), {"lat": h[1], "lng": h[2]})), 1)},
                "police": {"name": p[0], "km": round(planner.km(pt, type("R", (), {"lat": p[1], "lng": p[2]})), 1)}}
        if max(near["hospital"]["km"], near["police"]["km"]) > 60:
            near = None  # no sample contacts for this area yet: show nothing rather than help hundreds of km away
    emb = S["embassies"].get(home_country) if home_country != "India" else None
    return {"emergency": [{"number": n, "service": s} for n, s in S["emergency"]], "nearest": near, "women": S["women"], "scams": S["scams"],
            "visitor_essentials": S["visitor"] if home_country != "India" else [], "embassy": {"name": emb[0], "advice_site": emb[1]} if emb else None, "sample_data": True}


@router.get("/health", tags=["meta"])
def health(): return {"status": "ok"}


@router.get("/config", tags=["meta"])
def config():
    """Public page settings. The Analytics ID is only passed on when it looks like a real GA4 Measurement ID."""
    ga = settings.ga_id.upper()
    return {"ga_id": ga if re.fullmatch(r"G-[A-Z0-9]{4,20}", ga) else None}
