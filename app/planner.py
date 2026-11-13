"""Itinerary logic: selection, route ordering, optimisation, scheduling, costs, suggestions."""
import math
from itertools import combinations, permutations

WIN_START = {"sun": 330, "day": 540, "nt": 1110}  # minutes from midnight
WIN_RANK = {"sun": 0, "day": 1, "nt": 2}


def km(a, b) -> float:
    r = math.pi / 180
    dl, dn = (b.lat - a.lat) * r, (b.lng - a.lng) * r
    h = math.sin(dl / 2) ** 2 + math.cos(a.lat * r) * math.cos(b.lat * r) * math.sin(dn / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def route_len(places) -> float:
    return sum(km(places[i - 1], places[i]) for i in range(1, len(places)))


def crowd(place, hour: int) -> int:
    return round(100 * math.exp(-((hour - place.peak_hour) ** 2) / 14))


def best_hour(place) -> int:
    hs = range(math.ceil(place.open_hour), int(place.close_hour))
    return min(hs, key=lambda h: crowd(place, h)) if len(hs) else int(place.open_hour)


def order(places):
    """Nearest-neighbour route starting from the first place."""
    left, route = list(places), []
    if not left:
        return route
    route.append(left.pop(0))
    while left:
        left.sort(key=lambda p: km(route[-1], p))
        route.append(left.pop(0))
    return route


def pick_places(pool, days, per_day, interests, avoid_steep, who, arrival=False):
    per = min(per_day, 3) if who == "Seniors" else per_day
    pool = [p for p in pool if not (avoid_steep and p.steep) and not p.added_label]
    score = lambda p: p.popularity + 25 * len(set(p.tags.split(",")) & set(interests))
    top = sorted(pool, key=score, reverse=True)[: days * per]
    top.sort(key=lambda p: -p.lat)
    k = math.ceil(len(top) / days) if top else 0
    plan = [order(top[d * k:(d + 1) * k]) for d in range(days) if top[d * k:(d + 1) * k]]
    if arrival and plan:  # first day in a new city is a travel day: no sunrise visits
        moved = [p for p in plan[0] if p.window == "sun"]
        plan[0] = [p for p in plan[0] if p.window != "sun"]
        if moved and len(plan) > 1:
            plan[1] = order(plan[1] + moved)
    return plan


def split_days(total, weights):
    """Share `total` days across cities in proportion to `weights`, at least one day each."""
    n = len(weights); total = max(total, n); rest = total - n; w = sum(weights) or n
    extra = [int(rest * x / w) for x in weights]
    for i in sorted(range(n), key=lambda i: -(rest * weights[i] / w - extra[i]))[: rest - sum(extra)]:
        extra[i] += 1
    return [1 + e for e in extra]


def best_city_order(names, dist, start=None):
    """Order cities to minimise total road distance. `start` fixes the first city."""
    rest = [c for c in names if c != start]
    cands = [([start] if start else []) + list(p) for p in permutations(rest)]
    return min(cands, key=lambda c: sum(dist(c[i - 1], c[i]) for i in range(1, len(c))))


def optimise(places, start, end):
    """Fixed start and end, best order in between. Penalises sunrise->day->night order violations."""
    if len(places) < 3:
        return list(places)
    mid = [p for p in places if p not in (start, end)]
    rk = lambda p: WIN_RANK[p.window]
    pen = lambda a: 100 * sum(1 for i in range(1, len(a)) if rk(a[i]) < rk(a[i - 1]))
    cands = permutations(mid) if len(mid) <= 7 else [tuple(order(mid))]
    tail = [] if start is end else [end]
    best = min(([start, *m, *tail] for m in cands), key=lambda c: route_len(c) + pen(c))
    return best


def leg(a, b, mode="auto"):
    d = km(a, b)
    walk = d <= 1.5 and mode == "walk"
    auto, cab = round((30 + d * 14) / 5) * 5, round((60 + d * 18) / 5) * 5
    minutes = round(d * 13) if walk else round(d * (2.5 if mode == "cab" else 3) + 10)
    return {"km": round(d, 2), "minutes": minutes, "cost": 0 if walk else (cab if mode == "cab" else auto), "auto": auto, "cab": cab}


def schedule(places, manual=False, buffer=15, mode="auto", rain=False, earliest=0):
    """Return [(place, arrive_min, leg_from_previous)] using sunrise/day/night windows."""
    key = lambda ip: (0 if manual else WIN_RANK[ip[1].window] * 2 + (1 if rain and not ip[1].indoor and ip[1].window != "nt" else 0), ip[0])
    seq = [p for _, p in sorted(enumerate(places), key=key)]
    out, t, prev = [], 0, None
    for p in seq:
        st = WIN_START[p.window] + (90 if rain and not p.indoor and p.window != "nt" else 0)
        lg = leg(prev, p, mode) if prev else None
        t = max(st, (t + lg["minutes"] + buffer) if prev else st, 0 if prev else earliest)
        out.append((p, t, lg))
        t += p.visit_mins
        prev = p
    return out


def fit_day(places, earliest=0):
    """Drop stops a day cannot hold (a late arrival after travel, far-apart sights), so nothing is
    scheduled after its closing time or past midnight. Keeps as many stops as fit, most popular first."""
    def fits(sub):
        return all(arr + min(p.visit_mins, 45) <= min(p.close_hour, 24) * 60 for p, arr, _ in schedule(sub, earliest=earliest))
    for n in range(len(places), 0, -1):
        good = [list(c) for c in combinations(places, n) if fits(list(c))]
        if good:
            return max(good, key=lambda c: sum(p.popularity for p in c))
    if earliest:  # a long transfer can use up the whole day: leave it as a travel day rather than plan a visit after closing
        return []
    return [max(places, key=lambda p: p.popularity)] if places else []


def hhmm(m: int) -> str:
    return f"{(m // 60) % 24:02d}:{m % 60:02d}"


def day_costs(sched, foreign: bool, food=600):
    tickets = sum(p.price_foreign if foreign else p.price_in for p, _, _ in sched)
    travel = sum(lg["cost"] for _, _, lg in sched if lg)
    return {"tickets": tickets, "travel": travel, "food": food, "total": tickets + travel + food}


def day_suggestions(sched, nxt, ctx):
    """ctx: mood, photo_count, loved (place ids), unused places, next-day facts."""
    out, mood = [], ctx.get("mood")
    places = [p for p, _, _ in sched]
    if mood and mood <= 2:
        out.append("Today felt heavy. Start tomorrow later, or choose Lighter day to reduce the plan.")
    if mood and mood >= 3:
        out.append("You enjoyed today. Keep the same mix of calm and lively stops tomorrow.")
    kmd = route_len(places)
    if kmd > 12:
        out.append(f"You covered about {round(kmd)} km. Wear cushioned shoes and rest after lunch.")
    loved = [p for p in places if p.id in ctx.get("loved", set())]
    if loved and ctx.get("unused"):
        alt = min(ctx["unused"], key=lambda x: km(loved[0], x))
        out.append(f"You loved {loved[0].name}. Try {alt.name} nearby: {alt.feel}")
    if not ctx.get("photo_count"):
        out.append("No photos added for this day yet. Add a few so they appear in your trip recap and in the flashback we send a week after your trip.")
    if nxt is not None:
        if any(p.window == "sun" for p in nxt["places"]): out.append("Tomorrow has a sunrise visit. Sleep early and set an alarm.")
        if any(p.window == "nt" for p in nxt["places"]): out.append("Tomorrow ends with a night visit. Rest in the afternoon.")
        out += [f"{p.name} is closed tomorrow. Swap it before you sleep." for p in nxt["places"] if p.closed_weekday == nxt["weekday"]]
        out += [f"{n} is on tomorrow. {t}" for n, t in nxt["events"]]
        if nxt["kind"] == "rain": out.append("Rain is likely tomorrow. Carry an umbrella and keep indoor stops first.")
        if nxt["kind"] == "hot": out.append("Tomorrow will be hot. Carry water and start early.")
    return out
