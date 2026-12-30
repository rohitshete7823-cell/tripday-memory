# TripDay API

FastAPI backend for the TripDay trip planner prototype: itineraries, route optimisation, photos,
trip recap, feedback and the "relive your trip" flashback sent one week after a trip ends.

## Run
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # set SECRET_KEY first
uvicorn app.main:app --reload --env-file .env   # --env-file loads .env
```
Open http://localhost:8000/docs for the interactive API. Run tests with `pytest -q`.
Docker: `docker compose up --build`.

## The connected app
Start the server and open **http://localhost:8000/app/**. The same page as the prototype is served by the API, so there is no CORS setup.
It shows a sign-in screen first, then saves everything you do:

| In the app | Saved through |
|---|---|
| Let's plan the fun | `POST /trips` (the server's itinerary replaces the page's draft) |
| Skip, undo, add place, swap, move, Optimize route | `POST/DELETE /trips/{id}/stops`, `POST /trips/{id}/reorder` |
| Day mood and notes, stop mood and notes | `PUT .../days/{d}/log`, `PUT .../places/{pid}/log` |
| Take a photo, Choose from gallery, remove | `POST /trips/{id}/photos`, `DELETE /photos/{id}` |
| Feedback, Relive your trip | `POST /trips/{id}/feedback`, `POST/DELETE /trips/{id}/flashback` |
| Saved trips, Export my data, Delete account | `GET /trips`, `GET /me/export`, `DELETE /me` |
| Place data (prices, hours, closed days, queues, parking, etiquette, tips) | `GET /places?full=true` at start-up |
| Weather, season, best day, local events | `GET /trips/{id}/briefing` |
| Budget tab and day cost (only when the user turns budget on) | `GET /trips/{id}/costs` |
| Explore tab | `GET /trips/{id}/explore` |
| Day-end and recap suggestions | `GET /trips/{id}/recap` |
| Safety screen | `GET /safety` |
| Tips: post, vote, report | `GET/POST /places/{id}/tips`, `POST /tips/{id}/vote`, `POST /tips/{id}/report` |

Opened from anywhere else (for example the published demo), the page cannot reach the API and runs fully offline as before.
Browser test: `pip install playwright && playwright install chromium && python e2e/test_e2e_browser.py`.
Note: the sign-in token is kept in `localStorage` for simplicity. For production prefer an httpOnly cookie plus CSRF protection.

## Try it on your phone
The camera, photo picker and "share my location" only work on a secure (https) address, so use one of these.

**A. Quickest, no hosting (about 2 minutes).** Run the server on your computer and open it through a tunnel:
```bash
uvicorn app.main:app --port 8000
cloudflared tunnel --url http://localhost:8000      # prints an https://....trycloudflare.com address
```
Open that address followed by `/app/` on your phone. Stop the tunnel and the site is gone; your data stays on your computer.
For flashback links to work, start the server with `BASE_URL=<the https address>`.

**B. Hosted (Render, Railway or Fly.io).** Push this folder to a Git repository, then on Render choose New > Blueprint.
`render.yaml` builds the Dockerfile, creates a `SECRET_KEY`, mounts a 1 GB disk at `/data` and checks `/health`.
After the first deploy set `BASE_URL` to your https address and redeploy. Open `https://<your-app>/app/`.
Run only one copy of the app (the flashback scheduler and SQLite are single-instance).

## Main endpoints
| Area | Endpoints |
|---|---|
| Destinations | `GET /destinations` (states and cities), `GET /destinations/route?cities=A,B,C` (best order) |
| Auth | `POST /auth/register`, `POST /auth/login`, `GET /me`, `GET /me/export`, `DELETE /me` |
| Places | `GET /places`, `GET /places/{id}`, `GET/POST /places/{id}/tips`, `POST /tips/{id}/vote`, `POST /tips/{id}/report` |
| Trips | `POST /trips` (one city or `cities` + `city_days` for several; the first day in each new city is a travel day), `GET /trips`, `GET /trips/{id}?mode=&buffer=&rain=`, `POST /trips/{id}/optimize`, `POST /trips/{id}/reorder`, `POST /trips/{id}/stops`, `DELETE /trips/{id}/stops/{stop}`, `GET /trips/{id}/explore` |
| Optional budget | `GET /trips/{id}/costs?visitor=&mode=&budget=` (only call it if the user turned budgets on) |
| Briefing | `GET /trips/{id}/briefing` (weather, season, best day, events) |
| Diary | `PUT /trips/{id}/days/{d}/log`, `PUT /trips/{id}/places/{pid}/log` |
| Photos | `POST /trips/{id}/photos`, `GET /trips/{id}/photos`, `DELETE /photos/{id}` |
| Recap | `GET /trips/{id}/recap`, `POST /trips/{id}/feedback` |
| Flashback | `POST/GET/DELETE /trips/{id}/flashback` |
| Safety | `GET /safety?home_country=&lat=&lng=` |

## How the flashback works
1. The user ticks consent and gives an email or mobile number. The API stores it with a consent time.
2. `send_at` is 09:00 in the user's timezone on the last trip day plus `FLASHBACK_DELAY_DAYS` (7).
3. A background job (APScheduler, every 5 minutes) sends due messages with up to 4 photos as signed,
   expiring links (14 days) and an unsubscribe link. Without `SMTP_HOST`, messages are written to
   `MEDIA_DIR/outbox.log` so you can test safely.
4. SMS is a stub (`Mailer.send_sms`): connect Twilio, AWS SNS or similar before using it.

## Cities
All 28 states and 8 union territories are covered: 150 cities (up to five per state) and about 810 places.
- Jaipur, Mumbai, Pune, Nashik and Chhatrapati Sambhajinagar are written by hand in `app/data.py`.
- Every other city comes from the compact rows in `app/india_a.py`, `india_b.py` and `india_c.py` (`Name|kind|lat|lng|popularity`).
  `app/india.py` turns each row into a full place: its *kind* (fort, temple, beach, museum ...) supplies typical hours, prices,
  visit time, time-of-day window and advice, and each city gets a climate zone. Coordinates are approximate.
- To add a city, add a block to one of the `india_*.py` files. To add a state, also add its food line to `STATE_FOOD` in `app/india.py`.
  Existing databases pick up new cities on start-up (a city that already has places is left unchanged).
- Road distances between cities come from `TRANSFERS` where listed, otherwise from a straight-line estimate.
## Before going live
- Replace all **sample data** in `app/data.py` (prices, hours, closed days, events, phone numbers, coordinates) with verified sources.
- Set a long random `SECRET_KEY`; serve over HTTPS; restrict `CORS_ORIGINS`.
- Move photos to object storage (S3 or similar) and use Postgres (`DATABASE_URL=postgresql+psycopg://...`, add `psycopg[binary]`).
- Add rate limiting, email verification, password reset and a virus/size policy for uploads.
- Privacy: photos are re-encoded on upload (this strips EXIF/GPS). Add a privacy policy, consent records and a retention
  rule; `GET /me/export` and `DELETE /me` cover access and erasure requests. Have a lawyer review GDPR / UK GDPR needs.
- If the scheduler runs in several server copies, run it in only one (or use a task queue such as Celery) to avoid duplicate sends.
- Map distances are straight-line; use Mapbox, Google Maps or OSRM for real road routes.

## Hosting on Oracle Cloud Always Free
Files in `deploy/` run TripDay on one free Ubuntu server with automatic HTTPS (Caddy).
1. Create an Always Free Ubuntu 24.04 instance and allow TCP 80 and 443 in its subnet's security list.
2. On the server: `curl -fsSL https://raw.githubusercontent.com/rohitshete7823-cell/tripday-memory/main/deploy/setup.sh -o setup.sh && bash setup.sh <host>`
   where `<host>` is your domain, or `<ip-with-dashes>.sslip.io` until you have one.
3. Later updates: `bash ~/tripday/deploy/update.sh`. The database is backed up daily to `deploy/backups/`.
