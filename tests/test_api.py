import io, os
from datetime import datetime, timedelta
from PIL import Image
from conftest import signup
from app import planner
from app.core import SessionLocal, utcnow
from app.flashback import Mailer, run_due
from app.models import Flashback

TRIP = {"city": "Jaipur", "start_date": "2026-11-10", "days": 2, "who": "Couple", "pace": 4}


def mk(client, auth, **kw):
    r = client.post("/trips", json={**TRIP, **kw}, headers=auth)
    assert r.status_code == 201, r.text
    return r.json()


def jpeg(color=(200, 120, 60), size=(300, 200)):
    b = io.BytesIO(); Image.new("RGB", size, color).save(b, "JPEG"); return b.getvalue()


def test_auth_and_validation(client):
    assert client.post("/auth/register", json={"email": "bad", "password": "longenough1"}).status_code == 422
    assert client.post("/auth/register", json={"email": "x@example.com", "password": "short"}).status_code == 422
    h = signup(client, "dup@example.com")
    assert client.post("/auth/register", json={"email": "dup@example.com", "password": "correct-horse-1"}).status_code == 409
    assert client.post("/auth/login", json={"email": "dup@example.com", "password": "wrong-password"}).status_code == 401
    assert client.post("/auth/login", json={"email": "dup@example.com", "password": "correct-horse-1"}).status_code == 200
    assert client.get("/me", headers=h).json()["email"] == "dup@example.com"
    assert client.get("/me").status_code == 401


def test_itinerary_windows_and_closed_day(client, auth):
    flagged = 0
    for start in ("2026-11-12", "2026-11-13"):  # Thursday and Friday: Albert Hall is closed on Fridays (sample data)
        t = mk(client, auth, start_date=start)
        for d in t["days"]:
            times = [s["arrive_min"] for s in d["stops"]]
            assert times == sorted(times)  # sunrise -> day -> night order
            for s in d["stops"]:
                closed = "closed_this_day" in s["warnings"]
                assert closed == (s["place"]["name"] == "Albert Hall Museum" and d["weekday"] == "Friday")
                flagged += closed
                if s["place"]["window"] == "sun":
                    assert s["arrive"] < "09:00"
    assert flagged >= 1


def test_profile_filters(client, auth):
    t = mk(client, auth, avoid_steep=True, who="Seniors", pace=5, days=1, interests=["Food"])
    stops = t["days"][0]["stops"]
    assert len(stops) <= 3  # seniors capped
    steep = {"Amber Fort", "Nahargarh Fort", "Galta Ji", "Panna Meena ka Kund"}
    assert not steep & {s["place"]["name"] for s in stops}
    assert client.post("/trips", json={**TRIP, "city": "Nowhere"}, headers=auth).status_code == 404
    assert client.post("/trips", json={**TRIP, "days": 366}, headers=auth).status_code == 422


def test_optimize_revert_add_remove(client, auth):
    t = mk(client, auth, days=1, pace=5)
    day = t["days"][0]; ids = [s["stop_id"] for s in day["stops"]]
    first, last = day["stops"][0]["place"]["id"], day["stops"][-1]["place"]["id"]
    r = client.post(f"/trips/{t['id']}/optimize", json={"day_index": 0, "start_place_id": first, "end_place_id": last}, headers=auth).json()
    assert r["after_km"] <= r["before_km"] + 1e-6
    new = r["trip"]["days"][0]["stops"]
    assert new[0]["place"]["id"] == first and new[-1]["place"]["id"] == last
    rv = client.post(f"/trips/{t['id']}/reorder", json={"day_index": 0, "stop_ids": r["previous_stop_ids"]}, headers=auth)
    assert rv.status_code == 200 and [s["stop_id"] for s in rv.json()["days"][0]["stops"]] == r["previous_stop_ids"]
    assert client.post(f"/trips/{t['id']}/optimize", json={"day_index": 0, "start_place_id": first, "end_place_id": first}, headers=auth).status_code == 400
    ex = client.get(f"/trips/{t['id']}/explore", headers=auth).json()
    if ex:
        a = client.post(f"/trips/{t['id']}/stops", json={"place_id": ex[0]["id"]}, headers=auth)
        assert a.status_code == 201
        assert client.post(f"/trips/{t['id']}/stops", json={"place_id": ex[0]["id"]}, headers=auth).status_code == 409
        sid = next(s["stop_id"] for d in a.json()["days"] for s in d["stops"] if s["place"]["id"] == ex[0]["id"])
        assert client.delete(f"/trips/{t['id']}/stops/{sid}", headers=auth).status_code == 200


def test_planner_units():
    class P:  # minimal place
        def __init__(s, lat, lng, w="day", m=30, pk=12): s.lat, s.lng, s.window, s.visit_mins, s.peak_hour, s.indoor = lat, lng, w, m, pk, False
    a, b, c = P(0, 0), P(0, 0.1), P(0, 0.2)
    assert planner.optimise([a, c, b], a, c) == [a, b, c]
    night, sunrise = P(0, 0.05, "nt"), P(0, 0.06, "sun")
    s = planner.schedule([night, sunrise])
    assert s[0][0] is sunrise and s[0][1] == 330 and s[1][1] == 1110
    assert planner.hhmm(1110) == "18:30"


def test_costs_briefing_budget_optional(client, auth):
    t = mk(client, auth)
    c = client.get(f"/trips/{t['id']}/costs?visitor=foreign&budget=1500", headers=auth).json()
    i = client.get(f"/trips/{t['id']}/costs?visitor=indian", headers=auth).json()
    assert c["trip_total"] >= i["trip_total"] and all("over_budget" in d for d in c["days"]) and all("over_budget" not in d for d in i["days"])
    b = client.get(f"/trips/{t['id']}/briefing", headers=auth).json()
    assert b["days"][0]["season"] == "in season" and any(e["name"] == "Diwali" for d in b["days"] for e in d["events"])


def test_photos_privacy_and_ownership(client, auth):
    t = mk(client, auth)
    r = client.post(f"/trips/{t['id']}/photos", files={"file": ("a.jpg", jpeg(), "image/jpeg")}, data={"day_index": "0"}, headers=auth)
    assert r.status_code == 201, r.text
    assert client.post(f"/trips/{t['id']}/photos", files={"file": ("a.txt", b"not an image", "text/plain")}, headers=auth).status_code == 400
    assert client.post(f"/trips/{t['id']}/photos", files={"file": ("a.jpg", jpeg(), "image/jpeg")}, data={"day_index": "9"}, headers=auth).status_code == 400
    listing = client.get(f"/trips/{t['id']}/photos", headers=auth).json()
    assert len(listing) == 1
    img = client.get(listing[0]["url"].replace("http://localhost:8000", ""))
    assert img.status_code == 200 and img.headers["content-type"] == "image/jpeg"
    assert client.get("/public/photos/garbage").status_code == 401
    other = signup(client, "other@example.com")
    assert client.get(f"/trips/{t['id']}", headers=other).status_code == 404
    assert client.post(f"/trips/{t['id']}/photos", files={"file": ("a.jpg", jpeg(), "image/jpeg")}, headers=other).status_code == 404
    assert client.delete(f"/photos/{r.json()['id']}", headers=other).status_code == 404
    assert client.delete(f"/photos/{r.json()['id']}", headers=auth).status_code == 204


def test_recap_feedback(client, auth):
    t = mk(client, auth)
    d0 = t["days"][0]["stops"][0]["place"]["id"]
    client.put(f"/trips/{t['id']}/days/0/log", json={"mood": 4, "note": "Wonderful"}, headers=auth)
    client.put(f"/trips/{t['id']}/places/{d0}/log", json={"mood": 4}, headers=auth)
    assert client.put(f"/trips/{t['id']}/days/0/log", json={"mood": 9}, headers=auth).status_code == 422
    r = client.get(f"/trips/{t['id']}/recap", headers=auth).json()
    assert r["happiness"] == 4 and r["best_moment"] and len(r["days"]) == 2
    assert any("No photos added" in s for s in r["days"][1]["suggestions"])
    assert client.post(f"/trips/{t['id']}/feedback", json={}, headers=auth).status_code == 400
    assert client.post(f"/trips/{t['id']}/feedback", json={"rating": 4, "tags": ["Timing"], "text": "More night spots"}, headers=auth).status_code == 201


def test_flashback_flow(client, auth):
    t = mk(client, auth)  # ends 2026-11-11; +7 days = 2026-11-18 09:00 IST
    url = f"/trips/{t['id']}/flashback"
    assert client.post(url, json={"channel": "email", "destination": "me@example.com", "consent": False}, headers=auth).status_code == 400
    assert client.post(url, json={"channel": "email", "destination": "nope", "consent": True}, headers=auth).status_code == 400
    assert client.post(url, json={"channel": "sms", "destination": "12", "consent": True}, headers=auth).status_code == 400
    r = client.post(url, json={"channel": "email", "destination": "me@example.com", "consent": True}, headers=auth)
    assert r.status_code == 201 and r.json()["destination"] == "m***@example.com"
    assert r.json()["send_at_utc"].startswith("2026-11-18T03:30")
    client.post(f"/trips/{t['id']}/photos", files={"file": ("a.jpg", jpeg(), "image/jpeg")}, headers=auth)
    sent = []
    class Fake(Mailer):
        def send_email(self, to, subject, text, html): sent.append((to, subject, text))
    with SessionLocal() as db:
        assert run_due(db, Fake(), now=datetime(2026, 11, 17, 12)) == 0  # too early
        assert run_due(db, Fake(), now=datetime(2026, 11, 18, 4)) >= 1
    mine = [s for s in sent if s[0] == "me@example.com"]
    assert mine and "/public/photos/" in mine[0][2] and "unsubscribe" in mine[0][2]
    assert client.get(url, headers=auth).json()["status"] == "sent"
    assert client.post(url, json={"channel": "email", "destination": "me@example.com", "consent": True}, headers=auth).status_code == 409


def test_unsubscribe_and_cancel(client, auth):
    from app.core import make_token
    t = mk(client, auth)
    url = f"/trips/{t['id']}/flashback"
    client.post(url, json={"channel": "sms", "destination": "+91 98765 43210", "consent": True}, headers=auth)
    with SessionLocal() as db:
        fid = db.query(Flashback).filter(Flashback.trip_id == t["id"]).one().id
    assert client.get(f"/flashback/unsubscribe/{make_token({'kind': 'unsub', 'fid': fid}, 1)}").status_code == 200
    assert client.get(url, headers=auth).json()["status"] == "cancelled"
    assert client.get(f"/flashback/unsubscribe/{make_token({'kind': 'photo', 'pid': 1}, 1)}").status_code == 401


def test_tips_moderation_safety_export_delete(client, auth):
    pid = client.get("/places").json()[0]["id"]
    tid = client.post(f"/places/{pid}/tips", json={"note": "Go early, it is quiet"}, headers=auth).json()["id"]
    assert any(t["id"] == tid for t in client.get(f"/places/{pid}/tips").json())
    for _ in range(3): client.post(f"/tips/{tid}/report", headers=auth)
    assert not any(t["id"] == tid for t in client.get(f"/places/{pid}/tips").json())
    s = client.get("/safety?home_country=United%20States&lat=26.92&lng=75.82").json()
    assert s["embassy"]["name"].startswith("US Embassy") and s["nearest"]["hospital"]["name"] and s["visitor_essentials"]
    assert client.get("/safety").json()["embassy"] is None
    mk(client, auth)
    assert len(client.get("/me/export", headers=auth).json()["trips"]) == 1
    assert client.delete("/me", headers=auth).status_code == 204
    assert client.get("/me", headers=auth).status_code == 401


def test_connected_app_is_served(client):
    r = client.get("/app/")
    assert r.status_code == 200 and "TripDay" in r.text and 'src="api.js"' in r.text
    assert "apiCall" in client.get("/app/api.js").text
    home = client.get("/")
    assert home.status_code == 200 and "Plan India, day by day." in home.text and 'href="/app/"' in home.text


def test_full_catalogue_and_place_detail(client):
    full = client.get("/places?full=true").json()
    amber = next(p for p in full if p["name"] == "Amber Fort")
    assert amber["prices"]["foreign"] == 1000 and amber["steep"] is True and amber["peak_hour"] == 12 and amber["etiquette"]
    detail = client.get(f"/places/{amber['id']}").json()
    assert detail["crowd_by_hour"]["12"] == 100 and detail["best_hour"] == amber["best_hour"]
    albert = next(p for p in full if p["name"] == "Albert Hall Museum")
    assert albert["closed_weekday"] == 4  # Friday, Python weekday numbering


def test_long_trips_have_free_days(client, auth):
    t = mk(client, auth, days=30)
    assert len(t["days"]) == 30
    busy = [d for d in t["days"] if d["stops"]]
    assert 1 <= len(busy) <= 13 and len(busy) < 30  # sample catalogue has 13 places
    assert t["days"][-1]["stops"] == [] and t["days"][-1]["date"] == "2026-12-09"
    r = client.get(f"/trips/{t['id']}/recap", headers=auth)
    assert r.status_code == 200 and len(r.json()["days"]) == 30
    assert client.post(f"/trips/{t['id']}/stops", json={"place_id": client.get(f"/trips/{t['id']}/explore", headers=auth).json()[0]["id"], "day_index": 29}, headers=auth).status_code in (201, 409)
    big = mk(client, auth, days=365)
    assert len(big["days"]) == 365 and big["days"][364]["date"] == "2027-11-09"
    fb = client.post(f"/trips/{big['id']}/flashback", json={"channel": "email", "destination": "a@example.com", "consent": True}, headers=auth)
    assert fb.json()["send_at_utc"].startswith("2027-11-16T03:30")


def test_destinations_and_city_order(client):
    d = client.get("/destinations").json()
    assert [c["name"] for c in d["states"]["Maharashtra"]] == ["Mumbai", "Pune", "Nashik", "Chhatrapati Sambhajinagar", "Mahabaleshwar"]
    r = client.get("/destinations/route?cities=Pune,Chhatrapati%20Sambhajinagar,Mumbai,Nashik&start=Mumbai").json()
    assert r["order"][0] == "Mumbai" and sorted(r["order"]) == sorted(["Pune", "Nashik", "Mumbai", "Chhatrapati Sambhajinagar"])
    assert r["total_km"] == sum(l["km"] for l in r["legs"]) and r["total_km"] <= 150 + 210 + 200 + 1  # no worse than Mumbai-Pune-Nashik-Sambhajinagar
    assert client.get("/destinations/route?cities=Mumbai").status_code == 400
    assert client.get("/destinations/route?cities=Mumbai,Atlantis").status_code == 404


def test_multi_city_trip(client, auth):
    body = {"start_date": "2026-07-10", "days": 7, "who": "Couple", "pace": 4, "cities": ["Mumbai", "Pune", "Nashik"]}
    t = client.post("/trips", json=body, headers=auth).json()
    assert [c["city"] for c in t["cities"]] == ["Mumbai", "Pune", "Nashik"] and sum(c["days"] for c in t["cities"]) == 7
    assert len(t["days"]) == 7 and t["days"][0]["city"] == "Mumbai" and t["days"][-1]["city"] == "Nashik"
    assert [x["day_index"] for x in t["transfers"]] == [t["cities"][1]["start_day"], t["cities"][2]["start_day"]]
    arrival = t["days"][t["transfers"][0]["day_index"]]
    assert arrival["transfer"]["from"] == "Mumbai" and arrival["transfer"]["to"] == "Pune" and arrival["earliest_min"] >= 480 + 3.5 * 60
    assert all(s["arrive_min"] >= arrival["earliest_min"] for s in arrival["stops"]) and not any(s["place"]["window"] == "sun" for s in arrival["stops"])
    for d in t["days"]:
        assert all(s["place"]["city"] == d["city"] for s in d["stops"])
    br = client.get(f"/trips/{t['id']}/briefing", headers=auth).json()["days"]
    assert br[0]["kind"] == "rain" and br[0]["city"] == "Mumbai" and len(br[0]["strip"]) == 12 and "November" in br[0]["best_months"]
    ex = client.get(f"/trips/{t['id']}/explore", headers=auth).json()
    assert ex and {p["city"] for p in ex} <= {"Mumbai", "Pune", "Nashik"}
    assert client.get(f"/trips/{t['id']}/recap", headers=auth).status_code == 200
    # explicit split, validation
    ok = client.post("/trips", json={**body, "days": 6, "city_days": [1, 4, 1]}, headers=auth).json()
    assert [c["days"] for c in ok["cities"]] == [1, 4, 1]
    assert client.post("/trips", json={**body, "days": 6, "city_days": [1, 4, 2]}, headers=auth).status_code == 400
    assert client.post("/trips", json={**body, "days": 2}, headers=auth).status_code == 400
    assert client.post("/trips", json={**body, "cities": ["Mumbai", "Mumbai"]}, headers=auth).status_code == 400
    assert client.post("/trips", json={**body, "cities": ["Mumbai", "Atlantis"]}, headers=auth).status_code == 404
    t1 = client.get("/trips", headers=auth).json()
    assert any(x["city"] == "Mumbai · Pune · Nashik" for x in t1)


def test_maharashtra_closed_days_and_safety(client, auth):
    t = client.post("/trips", json={"start_date": "2026-11-09", "days": 3, "cities": ["Chhatrapati Sambhajinagar"], "pace": 5}, headers=auth).json()
    flagged = {s["place"]["name"]: d["weekday"] for d in t["days"] for s in d["stops"] if "closed_this_day" in s["warnings"]}
    for name, wd in flagged.items():
        assert (name, wd) in {("Ajanta Caves", "Monday"), ("Ellora Caves", "Tuesday")}
    s = client.get("/safety?lat=18.52&lng=73.85").json()
    assert "Pune" in s["nearest"]["hospital"]["name"] and "Pune" in s["nearest"]["police"]["name"]
    assert client.get("/places?city=Pune").json() and all(p["city"] == "Pune" for p in client.get("/places?city=Pune").json())


def test_travel_days_never_run_past_closing_or_midnight(client, auth):
    body = {"start_date": "2026-11-10", "days": 4, "who": "Solo", "pace": 4, "cities": ["Pune", "Mumbai", "Nashik", "Chhatrapati Sambhajinagar"]}
    t = client.post("/trips", json=body, headers=auth).json()
    for d in t["days"]:
        assert d["stops"]
        for s in d["stops"]:
            assert s["arrive_min"] < min(s["place"]["close_hour"], 24) * 60, (d["city"], s["place"]["name"], s["arrive"])


def test_all_india_catalogue_is_consistent():
    from statistics import median
    from app import data
    assert len(data.STATES) == 36 and all(1 <= len(cs) <= 5 for cs in data.STATES.values())
    names = [r[0] for rows in data.CATALOGUE.values() for r in rows]
    assert len(names) == len(set(names))  # the page looks places up by name
    for state, cities in data.STATES.items():
        assert state in data.STATE_FOOD
        for city in cities:
            rows = data.CATALOGUE[city]
            assert len(rows) >= 3 and city in data.CLIMATE and len(data.CLIMATE[city]) == 12 and data.BEST_MONTHS[city], city
            mid = type("P", (), {"lat": median(r[2] for r in rows), "lng": median(r[3] for r in rows)})
            for r in rows:  # catches mistyped coordinates
                assert 6 < r[2] < 36 and 68 < r[3] < 98 and planner.km(mid, type("P", (), {"lat": r[2], "lng": r[3]})) < 130, (city, r[0])


def test_every_city_plans_a_sane_trip(client, auth):
    from app import data
    for state, cities in data.STATES.items():
        body = {"start_date": "2027-01-11", "days": max(2, len(cities)), "who": "Couple", "pace": 4, "cities": cities}
        if len(cities) == 1:
            body = {"start_date": "2027-01-11", "days": 2, "who": "Couple", "pace": 4, "city": cities[0]}
        r = client.post("/trips", json=body, headers=auth)
        assert r.status_code == 201, (state, r.text)
        t = r.json()
        for d in t["days"]:
            assert d["stops"] or d["earliest_min"] >= 16 * 60, (state, d["city"])  # only a very long transfer may leave a day empty
            for s in d["stops"]:
                assert s["arrive_min"] < min(s["place"]["close_hour"], 24) * 60, (d["city"], s["place"]["name"], s["arrive"])
        for path in ("briefing", "costs", "explore", "recap"):
            assert client.get(f"/trips/{t['id']}/{path}", headers=auth).status_code == 200, (state, path)
    s = client.get("/safety?lat=11.67&lng=92.74").json()  # Port Blair: no sample contacts nearby, so none are shown
    assert s["nearest"] is None and client.get("/safety?lat=26.92&lng=75.82").json()["nearest"]

def test_config_passes_only_a_valid_analytics_id(client):
    from app.core import settings
    old = settings.ga_id
    try:
        for value, expected in (("", None), ("g-abc123xyz", "G-ABC123XYZ"), ("UA-1234-1", None), ("G-1<script>", None)):
            settings.ga_id = value
            assert client.get("/config").json() == {"ga_id": expected}, value
    finally:
        settings.ga_id = old

def test_city_pages_sitemap_and_robots(client):
    from app import data
    from app.public import slug
    idx = client.get("/cities")
    assert idx.status_code == 200 and "/city/jaipur" in idx.text and "Ladakh" in idx.text
    for c in ("Jaipur", "Chhatrapati Sambhajinagar", "Havelock (Swaraj Dweep)", "Leh"):
        r = client.get(f"/city/{slug(c)}")
        assert r.status_code == 200, c
        assert "Sample 2-day itinerary" in r.text and "Best time to visit" in r.text and 'rel="canonical"' in r.text and "application/ld+json" in r.text
        assert "/app/?city=" in r.text
    assert client.get("/city/atlantis").status_code == 404
    sm = client.get("/sitemap.xml")
    assert sm.headers["content-type"].startswith("application/xml") and sm.text.count("<url>") == 5 + sum(len(v) for v in data.STATES.values())
    rb = client.get("/robots.txt").text
    assert "Sitemap: " in rb and "Disallow: /shared/" in rb
    assert "Delete account" in client.get("/privacy").text


def test_share_plan_read_only_link(client, auth):
    t = mk(client, auth)
    assert t["shared"] is False
    url = client.post(f"/trips/{t['id']}/share", headers=auth).json()["url"]
    assert client.post(f"/trips/{t['id']}/share", headers=auth).json()["url"] == url  # same link when shared again
    token = url.rsplit("/", 1)[1]
    page = client.get(f"/shared/{token}")
    assert page.status_code == 200 and "noindex" in page.text and "Day 1" in page.text and "og:title" in page.text
    assert "@example.com" not in page.text  # no owner email on the shared page
    assert client.get(f"/trips/{t['id']}", headers=auth).json()["shared"] is True
    other = signup(client, "sharer-other@example.com")
    assert client.post(f"/trips/{t['id']}/share", headers=other).status_code == 404
    assert client.delete(f"/trips/{t['id']}/share", headers=auth).status_code == 204
    assert client.get(f"/shared/{token}").status_code == 404
    assert client.get("/shared/short").status_code == 404


def test_signup_and_login_attempt_limits(client):
    from app import routes
    from app.core import settings
    settings.rate_limits = True
    routes._hits.clear()
    try:
        codes = [client.post("/auth/register", json={"email": f"rl{i}@example.com", "password": "correct-horse-1"}).status_code for i in range(6)]
        assert codes[:5] == [201] * 5 and codes[5] == 429
        bad = [client.post("/auth/login", json={"email": "rl0@example.com", "password": "wrong-password"}).status_code for _ in range(11)]
        assert bad[:10] == [401] * 10 and bad[10] == 429
    finally:
        settings.rate_limits = False
        routes._hits.clear()

def test_search_console_verification_file(client):
    from app.core import settings
    old = settings.google_verify
    try:
        settings.google_verify = ""
        assert client.get("/google1a2b3c4d5e6f7a8b.html").status_code == 404
        settings.google_verify = "google1a2b3c4d5e6f7a8b.html"
        r = client.get("/google1a2b3c4d5e6f7a8b.html")
        assert r.status_code == 200 and r.text == "google-site-verification: google1a2b3c4d5e6f7a8b.html"
        assert client.get("/google0000000000000000.html").status_code == 404
    finally:
        settings.google_verify = old

def test_help_page_covers_every_tab(client):
    r = client.get("/help")
    assert r.status_code == 200 and 'rel="canonical"' in r.text
    for section in ('id="plan"', 'id="nearby"', 'id="tips"', 'id="safety"', 'id="kit"', 'id="share"', 'id="menu"', 'id="install"'):
        assert section in r.text, section
    assert 'href="/help"' in client.get("/cities").text  # footer link on every public page


def test_guest_plan_then_create_account_keeps_trips(client):
    g = client.post("/auth/guest").json()
    assert g["guest"] is True
    h = {"Authorization": "Bearer " + g["access_token"]}
    assert client.get("/me", headers=h).json() == {"id": client.get("/me", headers=h).json()["id"], "email": "", "home_country": "India", "guest": True}
    t = mk(client, h)
    up = client.post("/auth/upgrade", json={"email": "was-guest@example.com", "password": "correct-horse-1"}, headers=h)
    assert up.status_code == 200
    h2 = {"Authorization": "Bearer " + up.json()["access_token"]}
    me = client.get("/me", headers=h2).json()
    assert me["guest"] is False and me["email"] == "was-guest@example.com"
    assert [x["id"] for x in client.get("/trips", headers=h2).json()] == [t["id"]]
    assert client.post("/auth/login", json={"email": "was-guest@example.com", "password": "correct-horse-1"}).status_code == 200
    assert client.post("/auth/upgrade", json={"email": "again@example.com", "password": "correct-horse-1"}, headers=h2).status_code == 400


def test_guest_trips_move_to_account_after_login(client):
    real = signup(client, "claimer@example.com")
    g = client.post("/auth/guest").json()["access_token"]
    gh = {"Authorization": "Bearer " + g}
    t = mk(client, gh)
    r = client.post(f"/trips/{t['id']}/photos", files={"file": ("a.jpg", jpeg(), "image/jpeg")}, data={"day_index": "0"}, headers=gh)
    assert r.status_code == 201
    assert client.post("/auth/upgrade", json={"email": "claimer@example.com", "password": "correct-horse-1"}, headers=gh).status_code == 409
    assert client.post("/auth/claim", json={"guest_token": g}, headers=real).json() == {"moved": 1}
    assert t["id"] in [x["id"] for x in client.get("/trips", headers=real).json()]
    photos = client.get(f"/trips/{t['id']}/photos", headers=real).json()
    assert len(photos) == 1 and client.get(photos[0]["url"]).status_code == 200  # the photo file moved with the trip
    assert client.get("/me", headers=gh).status_code == 401  # the guest account is gone
    assert client.post("/auth/claim", json={"guest_token": g}, headers=real).json() == {"moved": 0}


def test_old_guests_are_purged_but_accounts_stay(client):
    from datetime import timedelta
    from app.core import SessionLocal, utcnow
    from app.models import User
    from app.routes import purge_guests
    g = client.post("/auth/guest").json()["access_token"]
    gh = {"Authorization": "Bearer " + g}
    mk(client, gh)
    gid = client.get("/me", headers=gh).json()["id"]
    keep = signup(client, "kept-user@example.com")
    with SessionLocal() as db:
        db.get(User, gid).created_at = utcnow() - timedelta(days=31)
        kid = db.query(User).filter(User.email == "kept-user@example.com").first().id
        db.get(User, kid).created_at = utcnow() - timedelta(days=400)
        db.commit()
        assert purge_guests(db) >= 1
    assert client.get("/me", headers=gh).status_code == 401
    assert client.get("/me", headers=keep).status_code == 200


def test_old_address_redirects_to_own_domain(client):
    from app.core import settings
    old = settings.canonical_host
    try:
        settings.canonical_host = ""
        assert client.get("/cities", headers={"host": "tripday-yjw1.onrender.com"}).status_code == 200
        settings.canonical_host = "tripday.example"
        r = client.get("/city/jaipur?x=1", headers={"host": "tripday-yjw1.onrender.com"}, follow_redirects=False)
        assert r.status_code == 301 and r.headers["location"] == "https://tripday.example/city/jaipur?x=1"
        assert client.get("/health", headers={"host": "tripday-yjw1.onrender.com"}).status_code == 200  # Render's health check keeps working
        assert client.get("/cities", headers={"host": "tripday.example"}).status_code == 200
    finally:
        settings.canonical_host = old


def test_checked_facts_reach_the_app_and_city_guides(client):
    from app import verified
    full = {(p["city"], p["name"]): p for p in client.get("/places?full=true").json()}
    taj = full[("Agra", "Taj Mahal")]
    assert taj["verified"] == {"on": verified.CHECKED, "source": "https://tajmahal.gov.in/ticketing.aspx"}
    assert taj["prices"]["indian"] == 50 and taj["prices"]["foreign"] == 1100 and taj["closed_weekday"] == 4
    assert "mausoleum" in taj["note"]
    red = full[("Old Delhi", "Red Fort")]
    assert red["verified"] is None and red["closed_weekday"] is None and "Mondays" in red["note"]  # corrected, no badge
    assert full[("Jaipur", "Hawa Mahal")]["prices"]["indian"] == 100
    assert full[("Kerala" if False else "Munnar", "Top Station")]["verified"] is None  # untouched places keep typical values
    for key in list(verified.VERIFIED) + list(verified.CORRECTED) + list(verified.ALERTS):
        assert key in full, key  # every entry names a real place
    page = client.get("/city/agra").text
    assert "✓ Verified" in page and "tajmahal.gov.in" in page and "closed Fridays" in page


def test_alerts_stop_after_their_end_date():
    from types import SimpleNamespace
    from app.routes import active_alert
    assert active_alert(SimpleNamespace(alert="x", alert_until="2999-01-01")) == "x"
    assert active_alert(SimpleNamespace(alert="x", alert_until="2000-01-01")) == ""
    assert active_alert(SimpleNamespace(alert="", alert_until="")) == ""


def test_seasonal_closures_warn_in_the_itinerary(client, auth):
    from app import verified
    full = {(p["city"], p["name"]): p for p in client.get("/places?full=true").json()}
    for key in verified.SEASONAL:
        assert key in full, key
    er = full[("Munnar", "Eravikulam National Park")]
    assert er["closed_months"] == [2, 3] and "calving" in er["note"]
    assert full[("Mysuru", "Mysore Palace")]["verified"]["source"].startswith("https://mysorepalace.karnataka.gov.in")
    pid = er["id"]
    for start, expect in (("2027-02-10", True), ("2027-11-10", False)):
        t = client.post("/trips", json={"city": "Munnar", "start_date": start, "days": 2, "who": "Couple", "pace": 5}, headers=auth).json()
        picked = any(s["place"]["id"] == pid for d in t["days"] for s in d["stops"])
        if expect:
            assert not picked  # not chosen automatically while usually closed
        if not any(s["place"]["id"] == pid for d in t["days"] for s in d["stops"]):
            t = client.post(f"/trips/{t['id']}/stops", json={"place_id": pid, "day_index": 0}, headers=auth).json()
        warns = [w for d in t["days"] for s in d["stops"] if s["place"]["id"] == pid for w in s["warnings"]]
        assert ("closed_this_season" in warns) is expect, start
