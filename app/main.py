import mimetypes, os
mimetypes.add_type("application/manifest+json", ".webmanifest")
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import inspect, text
from .core import Base, SessionLocal, engine, settings
from .data import apply_checked_facts, seed_places
from .flashback import Mailer, run_due
from .routes import purge_guests, router
from .public import router as public_router


def ensure_columns():
    """Tiny migration: add columns introduced after a database was first created."""
    have = {c["name"] for c in inspect(engine).get_columns("trips")}
    with engine.begin() as cn:
        for col in ("cities", "city_days", "share_token"):
            if col not in have:
                cn.execute(text(f"ALTER TABLE trips ADD COLUMN {col} TEXT DEFAULT ''"))
        have_p = {c["name"] for c in inspect(engine).get_columns("places")}
        for col in ("verified_on", "source", "note", "alert", "alert_until", "closed_months"):
            if col not in have_p:
                cn.execute(text(f"ALTER TABLE places ADD COLUMN {col} TEXT DEFAULT ''"))
        if "is_guest" not in {c["name"] for c in inspect(engine).get_columns("users")}:
            cn.execute(text("ALTER TABLE users ADD COLUMN is_guest BOOLEAN DEFAULT 0"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    ensure_columns()
    with SessionLocal() as db:
        seed_places(db)
        apply_checked_facts(db)
        purge_guests(db)
    sched = None
    if settings.scheduler:
        from apscheduler.schedulers.background import BackgroundScheduler
        mailer = Mailer()

        def job():
            with SessionLocal() as db:
                run_due(db, mailer)
        sched = BackgroundScheduler(timezone="UTC")
        sched.add_job(job, "interval", minutes=5, id="flashbacks", max_instances=1)

        def purge():
            with SessionLocal() as db:
                purge_guests(db)
        sched.add_job(purge, "interval", hours=24, id="guests", max_instances=1)
        sched.start()
    yield
    if sched:
        sched.shutdown(wait=False)


app = FastAPI(title="TripDay API", version="0.1.0", lifespan=lifespan,
              description="Day-by-day trip planner: itineraries, route optimisation, photos, recap and flashback.")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors, allow_methods=["*"], allow_headers=["*"])
app.add_middleware(GZipMiddleware, minimum_size=2000)  # the place catalogue is large
app.include_router(router)
app.include_router(public_router)


@app.middleware("http")
async def security_headers(request, call_next):
    host = (request.headers.get("host") or "").split(":")[0].lower()
    if settings.canonical_host and host.endswith(".onrender.com") and request.url.path != "/health":
        # one public address: old onrender.com links (and Google) move to the own domain for good
        q = ("?" + request.url.query) if request.url.query else ""
        return RedirectResponse(f"https://{settings.canonical_host}{request.url.path}{q}", status_code=301)
    r = await call_next(request)
    r.headers.setdefault("X-Content-Type-Options", "nosniff")
    r.headers.setdefault("Referrer-Policy", "same-origin")
    if request.url.path.startswith("/app"):  # always revalidate the page, so visitors get new versions after a deploy
        r.headers.setdefault("Cache-Control", "no-cache")
    return r


@app.get("/", include_in_schema=False)
def home():
    """The TripDay homepage (Three.js hero, night-to-day scroll). The planner is at /app/."""
    return FileResponse(os.path.join(os.path.dirname(__file__), "static", "landing.html"), media_type="text/html", headers={"Cache-Control": "no-cache"})


app.mount("/app", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "static"), html=True), name="app")
