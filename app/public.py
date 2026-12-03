"""Public, server-rendered pages that search engines and chat apps can read:
city guides (/cities, /city/{slug}), shared trip plans (/shared/{token}), the privacy policy,
sitemap.xml and robots.txt. The app itself stays at /app/."""
import json, re
from datetime import date
from html import escape
from urllib.parse import quote
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, Response
from sqlalchemy.orm import Session
from . import data, planner
from .core import get_db, settings
from .models import Place, Trip
from .routes import trip_view

router = APIRouter(include_in_schema=False)
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
ICON = "/app/icons/icon-512.png"


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


SLUGS = {slug(c): c for cs in data.STATES.values() for c in cs}


def base(request: Request) -> str:
    return str(request.base_url).rstrip("/")


def t12(m: int) -> str:
    h = (m // 60) % 24
    return f"{(h % 12) or 12}:{m % 60:02d} {'AM' if h < 12 else 'PM'}"


def hours(p) -> str:
    if p.open_hour <= 0 and p.close_hour >= 24:
        return "Open all day"
    f = lambda x: t12(round(x * 60))
    return f"Open {f(p.open_hour)} to {f(p.close_hour)}"


CSS = """
:root{--bg:#f5f6f8;--card:#fff;--ink:#14161a;--mut:#667085;--acc:#0f766e;--line:#e6e8ec;--g1:#0f766e;--g2:#1e3a8a;--g3:#7c3aed;color-scheme:light dark}
@media (prefers-color-scheme:dark){:root{--bg:#0e1013;--card:#16191d;--ink:#f2f3f5;--mut:#9aa0a9;--acc:#2dd4bf;--line:#2a2f36}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 -apple-system,BlinkMacSystemFont,"SF Pro Text","Helvetica Neue","Segoe UI",Roboto,system-ui,sans-serif}
a{color:var(--acc)}main{max-width:860px;margin:0 auto;padding:16px 16px 64px}
header{max-width:860px;margin:0 auto;padding:14px 16px;display:flex;justify-content:space-between;align-items:center;gap:12px}
header a.logo{font-weight:800;font-size:20px;color:var(--ink);text-decoration:none;letter-spacing:-.02em}
h1,h2,h3{letter-spacing:-.02em;line-height:1.2;margin:0 0 8px}h1{font-size:30px;font-weight:800}h2{font-size:21px;margin-top:28px}h3{font-size:17px}
.hero{background:linear-gradient(135deg,var(--g1),var(--g2) 62%,var(--g3) 120%);color:#fff;border-radius:22px;padding:28px 22px;box-shadow:0 18px 36px -12px rgba(16,24,40,.35)}
.hero p{opacity:.88;margin:6px 0 0}.hero a{color:#fff}
.card{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:16px;margin:12px 0;box-shadow:0 1px 2px rgba(16,24,40,.05),0 10px 24px -14px rgba(16,24,40,.2)}
.mut{color:var(--mut)}.small{font-size:14px}.row{display:flex;justify-content:space-between;gap:12px;align-items:baseline;flex-wrap:wrap}
.btn{display:inline-block;background:var(--acc);color:#fff;text-decoration:none;font-weight:700;padding:13px 22px;border-radius:14px;margin-top:14px;box-shadow:0 8px 18px -8px var(--acc)}
.hero .btn{background:#fff;color:#0f3d39}
.badge{display:inline-block;font-size:12px;font-weight:600;border-radius:999px;padding:2px 9px;background:color-mix(in srgb,var(--acc) 14%,transparent);color:var(--acc);margin-right:4px}
.stop{display:flex;gap:12px;padding:10px 0;border-top:1px solid var(--line)}.stop:first-of-type{border-top:0}.time{min-width:74px;font-weight:700;font-size:14px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:10px}.grid a{display:block;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 14px;text-decoration:none;color:var(--ink);font-weight:600}
.strip{display:flex;gap:3px;margin-top:8px}.strip i{flex:1;text-align:center;font-style:normal;font-size:11px;border-radius:6px;padding:4px 0;color:#fff}.g{background:#15803d}.y{background:#b45309}.r{background:#b91c1c}
footer{max-width:860px;margin:0 auto;padding:24px 16px 40px;font-size:14px;color:var(--mut)}footer a{margin-right:14px}
"""


def page(request: Request, title: str, desc: str, body: str, path: str, noindex=False, og_title=None) -> HTMLResponse:
    b = base(request)
    head = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{escape(title)}</title><meta name="description" content="{escape(desc)}">
<link rel="canonical" href="{b}{path}">{'<meta name="robots" content="noindex">' if noindex else ''}
<meta property="og:type" content="website"><meta property="og:site_name" content="TripDay">
<meta property="og:title" content="{escape(og_title or title)}"><meta property="og:description" content="{escape(desc)}">
<meta property="og:url" content="{b}{path}"><meta property="og:image" content="{b}{ICON}">
<meta name="theme-color" content="#0f766e"><link rel="icon" href="/app/icons/icon-192.png"><link rel="apple-touch-icon" href="/app/icons/apple-touch-icon.png">
<style>{CSS}</style></head><body>
<header><a class="logo" href="/cities">TripDay</a><a href="/app/" style="white-space:nowrap;font-weight:600">Plan a trip</a></header><main>"""
    foot = """</main><footer><a href="/cities">All destinations</a><a href="/app/">Trip planner</a><a href="/privacy">Privacy</a>
<div style="margin-top:8px">Opening hours, prices and travel times are typical values. Check locally before you go.</div></footer></body></html>"""
    return HTMLResponse(head + body + foot)


@router.get("/cities", response_class=HTMLResponse)
def cities(request: Request):
    parts = []
    for state, cs in data.STATES.items():
        links = "".join(f'<a href="/city/{slug(c)}">{escape(c)}</a>' for c in cs)
        parts.append(f"<h2>{escape(state)}</h2><div class=\"grid\">{links}</div>")
    n = sum(len(cs) for cs in data.STATES.values())
    body = f"""<div class="hero"><h1>Plan a trip anywhere in India</h1><p>Day-by-day travel plans for {n} destinations in every state and union territory:
best places, the right time of day for each, local food and the best months to go.</p><a class="btn" href="/app/">Plan my trip</a></div>{''.join(parts)}"""
    return page(request, "India travel plans for every state | TripDay", f"Free day-by-day trip plans for {n} Indian destinations, with timings, local tips and the best months to visit.", body, "/cities")


@router.get("/city/{name}", response_class=HTMLResponse)
def city(name: str, request: Request, db: Session = Depends(get_db)):
    c = SLUGS.get(name)
    if not c:
        raise HTTPException(404, "Destination not found")
    rows = db.query(Place).filter(Place.city == c).all()
    if not rows:
        raise HTTPException(404, "Destination not found")
    state = data.STATE_OF.get(c, "")
    top = sorted(rows, key=lambda p: -p.popularity)
    days = [d for d in planner.pick_places(rows, 2, 4, [], False, "Couple") if d]
    plan = ""
    for i, day in enumerate(days):
        stops = "".join(f'<div class="stop"><div class="time">{t12(arr)}</div><div><b>{escape(p.emoji)} {escape(p.name)}</b><div class="mut small">{escape(p.category)} · about {p.visit_mins} min</div></div></div>'
                        for p, arr, _ in planner.schedule(day))
        plan += f'<div class="card"><h3>Day {i + 1}</h3>{stops}</div>'
    climate = data.CLIMATE.get(c) or data.CLIMATE["Jaipur"]
    strip = "".join(f'<i class="{"g" if s >= 4 else "y" if s == 3 else "r"}" title="{MONTHS[m]}: {escape(note)}">{MONTHS[m][0]}</i>' for m, (_, _, _, s, note) in enumerate(climate))
    good = [MONTHS[m] for m, row in enumerate(climate) if row[3] >= 4]
    places = "".join(
        f'<div class="card"><div class="row"><h3>{escape(p.emoji)} {escape(p.name)}</h3><span>{"<span class=badge>Hidden gem</span>" if p.is_local else ""}</span></div>'
        f'<div class="mut small">{escape(p.category)} · {hours(p)} · plan about {p.visit_mins} min · quietest around {t12(planner.best_hour(p) * 60)}</div>'
        f'<p style="margin:8px 0 0">{escape(p.feel)}</p><p class="small" style="margin:6px 0 0"><b>Tip:</b> {escape(p.tip)}</p></div>' for p in top)
    events = [n for n, _, _, _ in data.EVENTS if c in data.EVENT_CITIES.get(n, [])]
    food = data.STATE_FOOD.get(state)
    near = [x for x in data.STATES.get(state, []) if x != c]
    near_html = f'<h2>More in {escape(state)}</h2><div class="grid">' + "".join(f'<a href="/city/{slug(x)}">{escape(x)}</a>' for x in near) + "</div>" if near else ""
    plan_url = f"/app/?city={quote(c)}"
    body = f"""<div class="hero"><p class="small" style="margin:0 0 6px"><a href="/cities">India</a> › {escape(state)}</p>
<h1>{escape(c)} trip plan: {len(top)} places, day by day</h1>
<p>A ready {len(days)}-day plan for {escape(c)}, timed so you reach each place at a good hour, plus the best months to visit and what to eat.</p>
<a class="btn" href="{plan_url}">Plan my {escape(c)} trip</a></div>
<h2>Sample {len(days)}-day itinerary</h2><p class="mut">Make it yours in the planner: change the days, pace and interests, reorder stops and track your budget.</p>{plan}
<h2>Best time to visit {escape(c)}</h2><div class="card"><b>{escape(data.BEST_MONTHS.get(c, ", ".join(good)))}</b><div class="strip">{strip}</div>
<div class="mut small" style="margin-top:6px">Green: best · Amber: fair · Red: hard going (heat, heavy rain or cold).</div>{f'<p class="small" style="margin:8px 0 0">Festivals: {escape(", ".join(events))}.</p>' if events else ''}</div>
{f'<h2>What to eat</h2><div class="card">Look for {escape(food)}.</div>' if food else ''}
<h2>Places to visit in {escape(c)}</h2>{places}
<div class="card"><h3>Ready to go?</h3><p class="mut" style="margin:0">Build your own plan for {escape(c)} with timings, routes, weather and local tips. Free.</p><a class="btn" href="{plan_url}">Start planning</a></div>
{near_html}"""
    ld = {"@context": "https://schema.org", "@type": "TouristDestination", "name": c, "containedInPlace": {"@type": "State", "name": state},
          "url": f"{base(request)}/city/{name}", "includesAttraction": [{"@type": "TouristAttraction", "name": p.name,
          "geo": {"@type": "GeoCoordinates", "latitude": p.lat, "longitude": p.lng}} for p in top[:10]]}
    body += f'<script type="application/ld+json">{json.dumps(ld).replace("</", "<\\/")}</script>'
    top3 = ", ".join(p.name for p in top[:3])
    return page(request, f"{c} trip plan: {len(top)} places to visit, best time and itinerary | TripDay",
                f"Plan a trip to {c}, {state}: {top3} and more, a {len(days)}-day itinerary, the best months to visit and what to eat.", body, f"/city/{name}")


@router.get("/shared/{token}", response_class=HTMLResponse)
def shared(token: str, request: Request, db: Session = Depends(get_db)):
    trip = db.query(Trip).filter(Trip.share_token == token).first() if len(token) >= 16 else None
    if not trip:
        raise HTTPException(404, "This shared plan was not found or is no longer shared")
    v = trip_view(db, trip)
    title = " and ".join([", ".join(c["city"] for c in v["cities"][:-1]), v["cities"][-1]["city"]]) if len(v["cities"]) > 1 else v["cities"][0]["city"]
    days = ""
    for d in v["days"]:
        when = date.fromisoformat(d["date"])
        tr = d.get("transfer")
        travel = f'<div class="mut small">Travel day: {escape(tr["from"])} to {escape(tr["to"])}, about {tr["km"]} km and {tr["hours"]} hours.</div>' if tr else ""
        stops = "".join(f'<div class="stop"><div class="time">{t12(s["arrive_min"])}</div><div><b>{escape(s["place"]["emoji"])} {escape(s["place"]["name"])}</b>'
                        f'<div class="mut small">{escape(s["place"]["category"])} · about {s["place"]["visit_mins"]} min</div></div></div>' for s in d["stops"]) or '<div class="mut">Free time</div>'
        days += f'<div class="card"><div class="row"><h3>Day {d["day_index"] + 1} · {escape(d["city"])}</h3><span class="mut small">{when.strftime("%a %d %b")}</span></div>{travel}{stops}</div>'
    n = len(v["days"])
    first = [s["place"]["name"] for d in v["days"] for s in d["stops"]][:3]
    city_link = f'/app/?city={quote(v["cities"][0]["city"])}'
    body = f"""<div class="hero"><p class="small" style="margin:0 0 6px">Shared trip plan</p><h1>{escape(title)}: {n} day{"s" if n > 1 else ""}</h1>
<p>Someone shared their TripDay itinerary with you.</p><a class="btn" href="{city_link}">Plan my own trip</a></div>{days}
<div class="card"><h3>Make your own plan</h3><p class="mut" style="margin:0">TripDay builds a day-by-day plan for any city in India, timed around opening hours and crowds. Free.</p><a class="btn" href="{city_link}">Start planning</a></div>"""
    return page(request, f"{title} trip plan ({n} days) | TripDay", "Day-by-day plan: " + ", ".join(first) + (" and more." if first else "."),
                body, f"/shared/{token}", noindex=True, og_title=f"{title} · {n}-day trip plan")


@router.get("/privacy", response_class=HTMLResponse)
def privacy(request: Request):
    contact = f'<a href="mailto:{escape(settings.contact_email)}">{escape(settings.contact_email)}</a>' if settings.contact_email else "the feedback form in the app"
    body = f"""<h1>Privacy policy</h1><p class="mut">Last updated 4 December 2026</p>
<div class="card"><h3>What TripDay stores</h3><ul>
<li><b>Your account:</b> email address and a securely hashed password (we never see or store the password itself).</li>
<li><b>Your trips:</b> destinations, dates, stops, notes, moods and the photos you add. Photos are re-encoded on upload, which removes location (GPS) data.</li>
<li><b>Feedback and tips</b> you choose to send or post. Tips you post are visible to other users without your email.</li>
<li><b>Trip flashback:</b> only if you turn it on, the email address or mobile number you give for it, with the time you agreed.</li>
<li><b>Shared plans:</b> if you share a plan, anyone with its link can see the itinerary (places, dates and times), not your notes, photos or email. You can stop sharing at any time.</li></ul></div>
<div class="card"><h3>Analytics</h3><p>Only if you tap <b>Allow</b> in the cookie notice, TripDay uses Google Analytics to count visits and see which screens are used.
Google sets cookies for this and processes the data under its own <a href="https://policies.google.com/privacy" rel="noopener">privacy policy</a>.
Your trips, notes and photos are never sent to Analytics. You can switch it off any time in the ☰ menu under Your data.</p></div>
<div class="card"><h3>Why we use it</h3><p>Only to run the trip planner for you: saving and showing your plans, sending the flashback you asked for, and improving the app. We do not sell your data or show ads.</p></div>
<div class="card"><h3>Where it is kept</h3><p>On servers run by our hosting provider, Render, in the United States. Connections are encrypted (HTTPS).</p></div>
<div class="card"><h3>Your choices and rights</h3><ul>
<li><b>See or download</b> your data: ☰ menu → Your data → Export my data.</li>
<li><b>Delete</b> your account, trips and photos: ☰ menu → Your data → Delete account. This is permanent.</li>
<li><b>Stop</b> analytics, flashbacks or sharing at any time in the app.</li></ul>
<p>We keep your data while your account exists and delete it when you delete your account. Questions or requests: {contact}.</p></div>"""
    return page(request, "Privacy policy | TripDay", "What TripDay stores, why, and how to see, download or delete your data.", body, "/privacy")


@router.get("/sitemap.xml")
def sitemap(request: Request):
    b = base(request)
    urls = ["/cities", "/app/", "/privacy"] + [f"/city/{s}" for s in SLUGS]
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        f"<url><loc>{escape(b + u)}</loc></url>\n" for u in urls) + "</urlset>\n"
    return Response(xml, media_type="application/xml")


@router.get("/{name}.html", response_class=PlainTextResponse)
def google_verification(name: str):
    """Google Search Console ownership file, served at the site root when GOOGLE_VERIFY_FILE names it."""
    want = settings.google_verify
    if not want or not re.fullmatch(r"google[0-9a-f]{8,32}\.html", want) or f"{name}.html" != want:
        raise HTTPException(404, "Not found")
    return f"google-site-verification: {want}"


@router.get("/robots.txt", response_class=PlainTextResponse)
def robots(request: Request):
    return f"User-agent: *\nAllow: /\nDisallow: /shared/\nDisallow: /me\nDisallow: /trips\nSitemap: {base(request)}/sitemap.xml\n"
