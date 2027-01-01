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


DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def closed(p) -> str:
    return f", closed {DAYS[p.closed_weekday]}s" if 0 <= p.closed_weekday <= 6 else ""


def fee(p) -> str:
    return f"₹{p.price_in} Indian / ₹{p.price_foreign} foreign" if (p.price_in or p.price_foreign) else "free entry"


def checked(p) -> str:
    """Verified badge with its source, the visitor note and any current notice."""
    from .routes import active_alert
    out = ""
    if p.verified_on:
        m = f"{MONTH_NAMES[int(p.verified_on[5:7]) - 1]} {p.verified_on[:4]}"
        out += f'<p class="small" style="margin:8px 0 0"><span class="badge">✓ Verified {m}</span> on the <a href="{escape(p.source)}" rel="noopener">official website</a></p>'
    if p.note:
        out += f'<p class="small" style="margin:6px 0 0">{escape(p.note)}</p>'
    alert = active_alert(p)
    if alert:
        out += f'<p class="small" style="margin:6px 0 0;border-left:3px solid #b91c1c;padding-left:8px"><b>Notice:</b> {escape(alert)}</p>'
    return out


def hours(p) -> str:
    if p.open_hour <= 0 and p.close_hour >= 24:
        return "Open all day"
    f = lambda x: t12(round(x * 60)) if x < 24 else "midnight"
    return f"Open {f(p.open_hour)} to {f(p.close_hour)}"


CSS = """
:root{--bg:#F8F9FA;--card:#FFFFFF;--h1c:#111827;--h2c:#1F2937;--ink:#374151;--mut:#6B7280;--acc:#6D28D9;--orange:#FF8A3D;--line:#E5E7EB;--g1:#3B1E6E;--g2:#1B2147;--g3:#FF8A3D;color-scheme:light dark}
@media (prefers-color-scheme:dark){:root{--bg:#121212;--card:#1E1E1E;--h1c:#F9FAFB;--h2c:#E5E7EB;--ink:#D1D5DB;--mut:#9CA3AF;--acc:#C4B5FD;--line:#2E2E2E}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 -apple-system,BlinkMacSystemFont,"SF Pro Text",Roboto,"Segoe UI",Inter,system-ui,sans-serif}
h1,h2{color:var(--h1c)}h3,header a.logo{color:var(--h2c)}.hero h1{color:#F9FAFB}.hero p{color:#E5E7EB}
a{color:var(--acc)}main{max-width:860px;margin:0 auto;padding:16px 16px 64px}
header{max-width:860px;margin:0 auto;padding:14px 16px;display:flex;justify-content:space-between;align-items:center;gap:12px}
header a.logo{font-weight:800;font-size:20px;color:var(--ink);text-decoration:none;letter-spacing:-.02em}
h1,h2,h3{letter-spacing:-.02em;line-height:1.2;margin:0 0 8px}h1{font-size:30px;font-weight:800}h2{font-size:21px;margin-top:28px}h3{font-size:17px}
.hero{background:linear-gradient(135deg,var(--g1),var(--g2) 62%,var(--g3) 120%);color:#F9FAFB;border-radius:22px;padding:28px 22px;box-shadow:0 18px 36px -12px rgba(16,24,40,.35)}
.hero p{opacity:.88;margin:6px 0 0}.hero a{color:#F9FAFB}
.card{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:16px;margin:12px 0;box-shadow:0 1px 2px rgba(16,24,40,.05),0 10px 24px -14px rgba(16,24,40,.2)}
.mut{color:var(--mut)}.small{font-size:14px}.row{display:flex;justify-content:space-between;gap:12px;align-items:baseline;flex-wrap:wrap}
.btn{display:inline-block;background:var(--orange);color:#111827;text-decoration:none;font-weight:700;padding:16px 24px;border-radius:999px;margin-top:16px;box-shadow:0 8px 24px -8px rgba(255,138,61,.7);transition:transform .16s cubic-bezier(.2,.8,.2,1),box-shadow .16s}
.btn:hover{transform:translateY(-2px);box-shadow:0 16px 32px -12px rgba(255,138,61,.8)}.btn:active{transform:scale(.96)}
@media (prefers-reduced-motion:reduce){.btn{transition:none}.btn:hover,.btn:active{transform:none}}
.badge{display:inline-block;font-size:12px;font-weight:600;border-radius:999px;padding:2px 9px;background:color-mix(in srgb,var(--acc) 14%,transparent);color:var(--acc);margin-right:4px}
.stop{display:flex;gap:12px;padding:10px 0;border-top:1px solid var(--line)}.stop:first-of-type{border-top:0}.time{min-width:74px;font-weight:700;font-size:14px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:10px}.grid a{display:block;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 14px;text-decoration:none;color:var(--ink);font-weight:600}
.strip{display:flex;gap:3px;margin-top:8px}.strip i{flex:1;text-align:center;font-style:normal;font-size:11px;border-radius:6px;padding:4px 0;color:#F9FAFB}.g{background:#15803d}.y{background:#b45309}.r{background:#b91c1c}
footer{max-width:860px;margin:0 auto;padding:24px 16px 40px;font-size:14px;color:var(--mut)}footer a{margin-right:14px}
.card ul{margin:6px 0 0;padding-left:20px}.card li{margin:5px 0}.card h3{margin-top:4px}
.toc{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0 4px}.toc a{background:var(--card);border:1px solid var(--line);border-radius:999px;padding:7px 13px;text-decoration:none;color:var(--ink);font-weight:600;font-size:14px}
h2[id]{scroll-margin-top:16px}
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
<meta name="theme-color" content="#F8F9FA" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#121212" media="(prefers-color-scheme: dark)"><link rel="icon" href="/app/icons/icon-192.png"><link rel="apple-touch-icon" href="/app/icons/apple-touch-icon.png">
<style>{CSS}</style></head><body>
<header><a class="logo" href="/">TripDay</a><a href="/app/" style="white-space:nowrap;font-weight:600">Plan a trip</a></header><main>"""
    foot = """</main><footer><a href="/cities">All destinations</a><a href="/app/">Trip planner</a><a href="/help">Help</a><a href="/privacy">Privacy</a>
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
        f'<div class="mut small">{escape(p.category)} · {hours(p)}{closed(p)} · {fee(p)} · plan about {p.visit_mins} min · quietest around {t12(planner.best_hour(p) * 60)}</div>'
        f'{checked(p)}<p style="margin:8px 0 0">{escape(p.feel)}</p><p class="small" style="margin:6px 0 0"><b>Tip:</b> {escape(p.tip)}</p></div>' for p in top)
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
<li><b>Planning without an account:</b> when you plan a trip without signing up, TripDay creates an anonymous guest account on this device, with no email. Guest accounts and their trips and photos are deleted automatically 30 days after they were created, unless you create a free account first.</li>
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


HELP = """
<div class="hero"><h1>How to use TripDay</h1><p>Every screen and feature in one place. Open the planner at any time and try them as you read.</p><a class="btn" href="/app/">Open the planner</a></div>
<nav class="toc" aria-label="Contents"><a href="#plan">🗺️ Plan</a><a href="#nearby">📍 Nearby</a><a href="#tips">🌿 Tips</a><a href="#safety">🛡️ Safety</a><a href="#kit">🎒 Kit</a><a href="#day-end">End of day</a><a href="#share">📤 Sharing</a><a href="#menu">☰ Menu</a><a href="#install">📲 Install</a><a href="#guides">🌍 City guides</a></nav>
<p class="mut small">On phones the tabs sit along the bottom; on laptops they are in the left sidebar. <b>Tips, Safety and Kit</b> appear once you have planned or opened a trip.</p>

<h2 id="plan">🗺️ Plan: build your trip</h2>
<div class="card"><h3>Before you plan</h3><ul>
<li><b>No sign-up needed:</b> just pick a destination and plan. Your trip is kept on this device for 30 days as a guest. To keep it for good and open it on any device, tap <b>Create account</b> (or <b>Log in</b>, and your guest trips move into your account).</li>
<li><b>Your saved trips:</b> every trip you have made. Tap <b>Open</b> to continue or <b>Delete</b> to remove it.</li>
<li><b>Choose where:</b> pick a <b>state</b>, then one or more <b>cities</b> (up to 5), or tap <b>Whole state</b>. All 28 states and 8 union territories are covered.</li>
<li><b>Several cities:</b> set the days in each city with <b>− / +</b>, change the order with ▲, or tap <b>Suggest best order</b> for the shortest road route.</li>
<li><b>Trip details:</b> start date and number of days (1 to 365); who is travelling (Solo, Couple, Family with kids, Seniors); pace (Relaxed 3 stops a day, Balanced 4, Packed 5); interests (History, Food, Spiritual, Views, Shopping).</li>
<li><b>Comfort options:</b> Avoid steep stairs, Track my budget, and a food preference (Veg, Jain, Halal).</li>
<li>Tap <b>Plan my days</b> and your day-by-day plan appears.</li></ul></div>
<p>Once your trip is planned, it has four views at the top:</p>
<div class="card"><h3>Overview</h3><ul>
<li><b>Weather:</b> typical weather for your dates, whether it is in season, and the best months to visit.</li>
<li><b>Where to stay:</b> the most central area for your stops.</li>
<li><b>Your days:</b> a summary of each day, plus events and festivals during your trip.</li>
<li><b>Before you go:</b> what to wear and pack, and temple etiquette.</li></ul></div>
<div class="card"><h3>Itinerary</h3><ul>
<li><b>Day buttons</b> switch between days. In multi-city trips each day shows its city, and travel days show the distance and journey time.</li>
<li><b>Each stop shows</b> arrival time, how long to spend, queue time, opening hours and how busy it is at that hour, with badges such as Sunrise visit, Night visit, Indoor, Closed this day and Book slot. Tap a stop for full details, the crowd chart and the best time to go.</li>
<li><b>Rearrange:</b> ▲ ▼ moves a stop, ✕ skips it (with <b>Undo</b>).</li>
<li><b>⚡ Optimize route:</b> pick a start and end point and TripDay reorders the stops in between to save travel time. <b>Revert</b> brings back the original order.</li>
<li><b>Adjust today&#39;s plan:</b> <b>Rain plan</b> moves indoor places first; <b>Lighter day</b> drops a stop; <b>Travel</b> switches Auto, Cab or Walk; <b>Buffer</b> adds 0, 15 or 30 minutes between stops.</li>
<li><b>Lunch and dinner</b> suggestions near your stops, based on local food and your food preference.</li>
<li><b>+ Add a place</b>, <b>Finish Day</b> and <b>Share this plan</b> are at the bottom.</li></ul></div>
<div class="card"><h3>Map</h3><p style="margin:0">Your day&#39;s stops in order on a map, with the total distance.</p></div>
<div class="card"><h3>Explore</h3><p style="margin:0">Places not yet in your trip: hidden gems, new spots and popular sights. Tap <b>Add</b> to put one into the best-fitting day.</p></div>
<div class="card"><h3>Budget <span class="mut small">(when Track my budget is on)</span></h3><p style="margin:0">Daily cost of tickets, getting around and food against your daily budget, plus a trip total. Choose Indian or foreign ticket rates. If a day is over budget, tap <b>Swap costliest stop</b>.</p></div>

<h2 id="nearby">📍 Nearby: what is around you</h2>
<div class="card"><ul><li>Tap <b>Share my location</b> to see the closest places, how far they are and how busy they are right now.</li><li>Tap any place for its full details.</li></ul></div>

<h2 id="tips">🌿 Tips: advice from locals</h2>
<div class="card"><ul><li>Tips from locals and travellers for every place in your trip, with the quietest time to go.</li>
<li><b>Post</b> your own tip, <b>▲</b> vote for helpful ones, and <b>Report</b> wrong or outdated ones. Tips reported several times are hidden.</li>
<li>Badges mark <b>Hidden gems</b> and <b>New spots</b>.</li></ul></div>

<h2 id="safety">🛡️ Safety: help when you need it</h2>
<div class="card"><ul><li><b>Emergency numbers:</b> 112 (all emergencies), 100 (police), 108 (ambulance), 1091 (women&#39;s helpline) and 1363 (tourist helpline). Tap a number to call.</li>
<li><b>Nearest hospital and police station</b> to your plan or location, where available.</li>
<li><b>Share my live location</b> with someone you trust.</li>
<li><b>Women&#39;s safety</b> advice and common <b>scam alerts</b>.</li>
<li><b>Foreign visitors:</b> set your home country in the ☰ menu to see visitor essentials and your embassy&#39;s details.</li></ul></div>

<h2 id="kit">🎒 Kit: get ready and remember the trip</h2>
<div class="card"><ul><li><b>Before you leave checklist:</b> bookings, ID, SIM, cash, insurance and more, with a progress count.</li>
<li><b>Offline and phrasebook:</b> save your plan on the device and open it without internet, plus useful local phrases.</li>
<li><b>Group trip:</b> add travel companions, vote on stops and split expenses.</li>
<li><b>Trip diary:</b> give each stop a mood, write a note and add a photo.</li>
<li><b>Trip recap:</b> places visited, distance, happiness score, best moment and photos; suggestions for your next trip; feedback on the plan; and <b>Relive your trip</b>, which sends your photos back to you a week after the trip if you ask for it.</li></ul></div>

<h2 id="day-end">🌙 End of each day</h2>
<div class="card"><p style="margin:0">Tap <b>Finish Day</b> to rate the day, add up to 6 photos (take one or choose from the gallery) and get tips for tomorrow, such as an early sunrise visit or a place that is closed. On the last day, tap <b>Finish tour and see recap</b>.</p></div>

<h2 id="share">📤 Sharing your plan</h2>
<div class="card"><ul><li>At the bottom of the itinerary, tap <b>Share on WhatsApp</b> to send friends a link to a read-only copy of your plan.</li>
<li><b>More ways to share</b> (or <b>Copy link</b>) uses your phone&#39;s share menu.</li>
<li>Your notes, photos and email are never shown. <b>Stop sharing</b> turns the link off at once.</li></ul></div>

<h2 id="menu">☰ Menu (top right, on every screen)</h2>
<div class="card"><ul><li><b>Get the TripDay app:</b> install it on this device.</li>
<li><b>Account:</b> your email and Log out, or Create account and Log in when you are planning as a guest.</li>
<li><b>Your data:</b> Export my data, Delete account, and turn Analytics cookies on or off.</li>
<li><b>Visitor settings:</b> home country, language preview, km or miles, °C or °F, 12- or 24-hour clock, price currency and your own background photo.</li>
<li>Links to <b>Help</b>, the <b>Privacy policy</b> and <b>All destinations</b>.</li></ul></div>

<h2 id="install">📲 Install TripDay as an app</h2>
<div class="card"><ul><li><b>Android (Chrome):</b> ☰ menu → <b>Install app</b>, or Chrome&#39;s ⋮ menu → <b>Install app</b> / <b>Add to Home screen</b>.</li>
<li><b>iPhone or iPad (Safari):</b> tap <b>Share</b> (the square with an arrow) → <b>Add to Home Screen</b> → <b>Add</b>.</li>
<li><b>Laptop (Chrome or Edge):</b> click the install icon at the right of the address bar, or ☰ menu → <b>Install app</b>.</li></ul>
<p class="mut small" style="margin:8px 0 0">The app updates itself; you never need to reinstall.</p></div>

<h2 id="guides">🌍 City guides</h2>
<div class="card"><p style="margin:0"><a href="/cities">All destinations</a> has a free guide for each of 150 places: a sample 2-day plan, the best months, food to try and every sight, with a <b>Plan my trip</b> button that opens the planner with that city already chosen. No sign-in needed.</p></div>
<div class="card"><h3>Ready to plan?</h3><p class="mut" style="margin:0">Pick a destination and get a day-by-day plan in under a minute. Free.</p><a class="btn" href="/app/">Open the planner</a></div>
"""


@router.get("/help", response_class=HTMLResponse)
def help_page(request: Request):
    return page(request, "How to use TripDay: every feature explained | TripDay",
                "A guide to every TripDay screen: planning, itinerary, map, budget, nearby places, local tips, safety, trip kit, sharing and installing the app.",
                HELP, "/help")


@router.get("/sitemap.xml")
def sitemap(request: Request):
    b = base(request)
    urls = ["/", "/cities", "/app/", "/help", "/privacy"] + [f"/city/{s}" for s in SLUGS]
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
