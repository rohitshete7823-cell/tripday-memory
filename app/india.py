"""Builds the all-India sample catalogue from the compact rows in india_a/b/c.

Every place gets its hours, prices, visit time, time-of-day window and advice from its *kind*, so the
numbers are typical values, not checked facts. Coordinates are approximate. SAMPLE data: verify before launch."""
from . import india_a, india_b, india_c

P_GATE, P_TOWN, P_WALK = ("Paid parking near the entrance.", "Parking is tight. A cab or auto is easier.", "Park in town and walk the last stretch.")
SHOES = "Remove shoes, dress modestly and ask before taking photos inside."

# kind: category, emoji, mins, peak hour, open, close, window, tags, steep, indoor, price Indian, price foreign, queue, feel, tip, parking, etiquette
KINDS = {
 "fort": ("Fort", "🏰", 120, 12, 8, 18, "day", "History,Views", 1, 0, 50, 300, 15, "Old ramparts, gateways and wide views.", "Go early, before the heat and the tour groups. Carry water.", P_GATE, "Hire licensed guides at the ticket counter and agree the fee first."),
 "palace": ("Palace", "👑", 90, 13, 9.5, 17.5, "day", "History", 0, 1, 100, 500, 15, "Royal halls, courtyards and collections.", "Allow extra time for the museum rooms. An audio guide helps.", P_GATE, "Camera tickets apply in some rooms. No flash."),
 "temple": ("Temple", "🛕", 60, 10, 5.5, 21, "day", "Spiritual", 0, 1, 0, 0, 20, "An important place of worship with a steady flow of pilgrims.", "Weekday mornings are calmer than weekends and festival days.", P_WALK, SHOES),
 "etemple": ("Temple", "🪔", 60, 19, 5.5, 22, "nt", "Spiritual", 0, 1, 0, 0, 20, "Lamps, bells and chanting during the evening prayers.", "Arrive 30 minutes before the evening prayers for a good spot.", P_WALK, SHOES),
 "ghat": ("River ghat", "🪔", 60, 19, 5, 22, "nt", "Spiritual", 0, 0, 0, 0, 0, "Evening lamps and prayers by the water.", "Arrive 30 to 45 minutes before the evening aarti to get a place.", P_WALK, "Remove shoes near the water. Ask before photographing worshippers."),
 "sghat": ("Morning experience", "🌅", 75, 6, 4.5, 10, "sun", "Views,Spiritual", 0, 0, 0, 0, 0, "The place at its best in the first light of the day.", "Be there by sunrise. Agree any boat or guide price before you start.", P_TOWN, "Ask before photographing people."),
 "mosque": ("Mosque", "🕌", 45, 13, 7, 19, "day", "Spiritual,History", 0, 1, 0, 0, 0, "A historic mosque with fine arches and a calm courtyard.", "Avoid prayer times, especially Friday midday.", P_TOWN, "Cover your head, shoulders and knees. Remove shoes."),
 "dargah": ("Dargah", "🕌", 45, 18, 5.5, 22, "nt", "Spiritual", 0, 0, 0, 0, 15, "A much-visited shrine, lively with qawwali in the evening.", "Evenings are the most atmospheric. Watch your belongings in the crowd.", P_TOWN, "Cover your head and dress modestly. Remove shoes."),
 "church": ("Church", "⛪", 40, 11, 8, 18, "day", "History,Spiritual", 0, 1, 0, 0, 0, "A historic church with a quiet interior.", "Mornings are quiet. Services may limit visits on Sundays.", P_TOWN, "Keep voices low. Dress modestly."),
 "gurudwara": ("Gurudwara", "🙏", 75, 18, 4, 23, "day", "Spiritual,Food", 0, 1, 0, 0, 15, "Calm prayer halls and a free community kitchen open to all.", "Eat at the langar. Early morning and late evening are the most peaceful.", P_TOWN, "Cover your head and remove shoes. No tobacco or alcohol."),
 "monastery": ("Monastery", "☸️", 60, 10, 7, 18, "day", "Spiritual,Views", 1, 1, 30, 50, 0, "Prayer halls, butter lamps and mountain views.", "Morning prayers are the best time to visit.", P_GATE, "Walk clockwise, keep quiet and ask before taking photos inside."),
 "stupa": ("Buddhist site", "☸️", 60, 10, 6, 18, "day", "History,Spiritual", 0, 0, 30, 300, 5, "An old Buddhist site with a calm, open setting.", "Go early or late in the afternoon for soft light and fewer groups.", P_GATE, "Walk clockwise. Do not climb on the monuments."),
 "museum": ("Museum", "🏛️", 75, 13, 10, 17, "day", "History", 0, 1, 30, 300, 5, "Galleries that explain the history and people of the region.", "A good stop for the hot or rainy part of the day.", P_GATE, "Some galleries do not allow photos. Ask first."),
 "monument": ("Monument", "🏛️", 60, 11, 6, 18, "day", "History", 0, 0, 40, 600, 15, "A landmark of the region's history and craftsmanship.", "Go at opening time for soft light and short queues.", P_GATE, "Do not touch carvings. Tripods and drones need permission."),
 "memorial": ("Memorial", "🕊️", 60, 11, 9, 18, "day", "History", 0, 0, 0, 0, 5, "A quiet memorial to people and events that shaped the country.", "Read the displays first. They give the place its meaning.", P_GATE, "Keep voices low and treat the site with respect."),
 "caves": ("Caves", "🗿", 120, 11, 9, 17, "day", "History", 1, 0, 40, 600, 15, "Rock-cut or natural caves reached by steps and paths.", "Wear shoes with grip and carry a torch or phone light.", P_GATE, "Do not touch carvings or formations. No flash."),
 "beach": ("Beach", "🏖️", 90, 16, 6, 19, "day", "Views,Food", 0, 0, 0, 0, 0, "Sand, sea breeze and beach shacks.", "Go in the morning or late afternoon. The midday sun is harsh.", P_TOWN, "Swim only where lifeguards allow. Carry your litter back."),
 "lake": ("Lake", "🚣", 60, 16, 6, 19, "day", "Views", 0, 0, 0, 0, 0, "Open water and easy walks along the shore.", "Late afternoon light is best. Boating closes before dark.", P_GATE, "Wear a life jacket on boats. Do not litter."),
 "garden": ("Garden", "🌳", 60, 16, 6, 19, "day", "Views", 0, 0, 20, 100, 0, "Lawns, trees and shaded paths for an easy walk.", "Mornings and late afternoons are the most pleasant.", P_GATE, "Keep off flower beds. Carry litter out."),
 "view": ("Viewpoint", "🌄", 45, 6, 4, 19, "sun", "Views", 0, 0, 0, 0, 0, "A wide view that is at its best around sunrise.", "Arrive before sunrise and carry a warm layer.", P_GATE, "Stay behind railings. Carry litter out."),
 "sunset": ("Sunset spot", "🌇", 60, 18, 10, 21, "nt", "Views", 0, 0, 0, 0, 0, "The best place in town to end the day.", "Arrive 30 minutes before sunset for a good spot.", P_TOWN, "Keep noise low and carry your litter out."),
 "hill": ("Hill walk", "🥾", 150, 8, 5, 17, "sun", "Views", 1, 0, 0, 0, 0, "A walk or trek with open views.", "Start early, carry water and wear shoes with grip. Take a local guide on long trails.", P_WALK, "Stay on the trail and take litter home."),
 "falls": ("Waterfall", "💦", 75, 12, 8, 17, "day", "Views", 1, 0, 20, 50, 0, "Falling water, spray and green surroundings.", "Flow is best just after the rains. Steps can be slippery.", P_GATE, "Swim only where it is allowed. Rocks are slippery."),
 "park": ("Wildlife park", "🐅", 180, 7, 6, 17, "sun", "Views", 0, 0, 300, 1500, 20, "Forest, birds and a chance of seeing big wildlife.", "Book safaris ahead. Early morning drives see the most.", P_GATE, "Stay in the vehicle, keep quiet and never feed animals."),
 "market": ("Market", "🛍️", 75, 19, 10, 22, "nt", "Shopping,Food", 0, 0, 0, 0, 0, "Busy lanes of local shops, crafts and snacks.", "Evenings are liveliest. Compare a few shops before buying.", P_TOWN, "Bargain politely. Keep bags zipped in crowds."),
 "food": ("Food street", "🍢", 60, 20, 11, 23.5, "nt", "Food", 0, 0, 0, 0, 0, "The local favourites, eaten the way residents do.", "Pick busy stalls with a fast turnover. Carry small cash.", P_TOWN, "Tipping is not expected at stalls."),
 "tea": ("Estate visit", "🍃", 75, 10, 8, 17, "day", "Views,Food", 0, 0, 100, 200, 0, "Green slopes, a factory tour and a tasting.", "Morning tours show the most activity.", P_GATE, "Stay on marked paths and do not pick leaves or fruit."),
 "town": ("Heritage walk", "🚶", 90, 10, 7, 20, "day", "History,Shopping", 0, 0, 0, 0, 0, "Old streets best explored on foot.", "Start early, before traffic and heat build up.", P_TOWN, "Ask before photographing people or homes."),
 "village": ("Village visit", "🏡", 90, 10, 7, 18, "day", "History,Views", 0, 0, 0, 0, 0, "Local life, crafts and traditions at a slow pace.", "Go with a local guide and buy crafts directly from the makers.", P_WALK, "Ask before taking photos and before entering homes."),
 "ride": ("Scenic ride", "🚠", 90, 11, 9, 17, "day", "Views", 0, 0, 200, 600, 30, "A ride that is an experience in itself.", "Book ahead in season. Weather can stop services.", P_GATE, "Follow the operator's safety instructions."),
 "island": ("Island trip", "🏝️", 180, 10, 8, 16, "day", "Views", 0, 0, 300, 600, 20, "A short boat trip to a quieter shore.", "Take a morning boat. The last one back leaves mid-afternoon.", "Park near the jetty.", "Wear a life jacket and carry your litter back."),
 "backwater": ("Backwaters", "🛶", 150, 11, 8, 17, "day", "Views,Food", 0, 0, 500, 500, 0, "Slow water, palms and village life from a boat.", "Small canoes reach narrow canals that houseboats cannot.", "Park near the jetty.", "Agree the price and route before boarding."),
 "valley": ("Valley", "🏞️", 120, 11, 7, 18, "day", "Views", 0, 0, 0, 0, 0, "Open meadows and mountain scenery.", "Weather changes fast. Carry a warm, waterproof layer.", P_GATE, "Agree pony and activity prices first. Carry litter out."),
 "pass": ("Mountain pass", "🏔️", 90, 11, 7, 16, "day", "Views", 0, 0, 0, 0, 0, "A high road with thin air and huge views.", "Check permits and road status the day before. Go slowly at altitude.", "Stop only at marked bays.", "Do not stay long at altitude. Carry ID and permits."),
 "desert": ("Desert", "🐪", 150, 17, 15, 21, "nt", "Views", 0, 0, 100, 100, 0, "Open desert that glows at sunset.", "Arrive an hour before sunset. Nights get cold.", P_GATE, "Agree camel or jeep prices first. Leave no litter."),
 "show": ("Evening show", "🎆", 60, 19, 16, 21, "nt", "History", 0, 0, 100, 300, 20, "An evening performance or ceremony.", "Reach 45 minutes early for a seat. Check the timing, which changes by season.", P_GATE, "Follow staff instructions on seating and photos."),
}
ROW_KEYS = ["name", "category", "lat", "lng", "popularity", "visit_mins", "peak_hour", "open_hour", "close_hour", "window", "tags", "steep", "indoor",
            "price_in", "price_foreign", "closed_weekday", "queue_mins", "emoji", "feel", "tip", "parking", "etiquette", "is_local", "added_label"]

_NOTE = {"fine": "Pleasant and mostly dry.", "hot": "Hot afternoons.", "rain": "Rainy season with regular showers.", "cold": "Cold, with chilly mornings and nights."}
_NOTE1 = {"hot": "Extreme heat.", "rain": "Very heavy rain. Expect delays.", "cold": "Severe cold. Many roads and passes are closed."}


def _zone(best, *months):
    return best, [(h, l, k, s, _NOTE1.get(k, _NOTE[k]) if s == 1 else _NOTE[k]) for h, l, k, s in months]


# climate zone: best months, then (high C, low C, kind, season score 1-5) for Jan..Dec. Typical values.
ZONES = {
 "NP": _zone("October to March", (20,7,"cold",4),(24,10,"fine",5),(30,15,"fine",5),(37,21,"hot",2),(40,26,"hot",1),(39,28,"hot",1),(35,27,"rain",2),(34,26,"rain",2),(34,24,"rain",3),(33,19,"fine",5),(28,13,"fine",5),(22,8,"cold",4)),
 "DS": _zone("October to March", (24,8,"fine",5),(27,11,"fine",5),(33,17,"fine",4),(38,22,"hot",2),(42,26,"hot",1),(41,28,"hot",1),(37,27,"hot",2),(35,26,"rain",2),(36,24,"hot",3),(35,19,"fine",4),(30,13,"fine",5),(25,9,"fine",5)),
 "HH": _zone("March to June and September to November", (9,1,"cold",3),(11,3,"cold",3),(16,7,"fine",4),(20,11,"fine",5),(24,14,"fine",5),(24,16,"fine",4),(21,16,"rain",2),(20,15,"rain",2),(20,13,"rain",3),(18,10,"fine",5),(14,5,"fine",4),(11,2,"cold",3)),
 "HA": _zone("June to September", (-3,-15,"cold",1),(0,-12,"cold",1),(6,-6,"cold",2),(12,-1,"cold",3),(17,3,"fine",4),(22,7,"fine",5),(25,10,"fine",5),(24,10,"fine",5),(21,5,"fine",5),(14,-1,"cold",3),(7,-7,"cold",2),(1,-12,"cold",1)),
 "KV": _zone("April to October, or December to February for snow", (6,-2,"cold",3),(9,0,"cold",3),(15,4,"fine",4),(20,8,"fine",5),(25,11,"fine",5),(29,15,"fine",5),(31,18,"fine",4),(30,18,"fine",4),(27,13,"fine",5),(22,6,"fine",5),(15,1,"cold",3),(8,-2,"cold",3)),
 "WC": _zone("November to February", (32,21,"fine",5),(32,22,"fine",5),(33,24,"hot",4),(34,26,"hot",3),(34,27,"hot",2),(31,25,"rain",1),(29,24,"rain",1),(29,24,"rain",2),(30,24,"rain",3),(32,24,"fine",4),(33,23,"fine",5),(32,21,"fine",5)),
 "EC": _zone("December to March", (29,21,"fine",5),(31,22,"fine",5),(33,24,"hot",4),(35,26,"hot",2),(38,28,"hot",1),(37,27,"hot",2),(35,26,"hot",3),(34,25,"rain",3),(34,25,"rain",3),(32,24,"rain",2),(29,23,"rain",2),(29,22,"fine",4)),
 "DC": _zone("October to February", (28,15,"fine",5),(31,17,"fine",5),(34,20,"hot",3),(36,23,"hot",2),(36,23,"hot",2),(31,21,"rain",3),(29,20,"rain",3),(28,20,"rain",3),(29,20,"rain",3),(29,19,"fine",4),(28,16,"fine",5),(27,14,"fine",5)),
 "SH": _zone("October to May", (21,8,"fine",5),(22,9,"fine",5),(24,11,"fine",5),(25,13,"fine",5),(25,14,"fine",4),(21,14,"rain",2),(19,13,"rain",1),(19,13,"rain",2),(20,13,"rain",3),(21,12,"rain",3),(20,10,"fine",4),(20,8,"fine",5)),
 "EP": _zone("October to March", (26,14,"fine",5),(29,17,"fine",5),(34,22,"hot",3),(36,25,"hot",2),(36,26,"hot",2),(34,27,"rain",2),(32,26,"rain",2),(32,26,"rain",2),(32,26,"rain",3),(32,24,"fine",4),(30,19,"fine",5),(27,14,"fine",5)),
 "NE": _zone("October to April", (23,10,"fine",5),(25,12,"fine",5),(29,16,"fine",5),(30,20,"rain",3),(31,22,"rain",2),(31,25,"rain",1),(31,25,"rain",1),(32,25,"rain",1),(31,24,"rain",2),(29,21,"fine",4),(27,16,"fine",5),(24,11,"fine",5)),
 "CI": _zone("October to March", (27,11,"fine",5),(30,13,"fine",5),(35,18,"hot",3),(39,23,"hot",2),(41,26,"hot",1),(36,25,"rain",2),(30,23,"rain",3),(29,23,"rain",3),(31,22,"rain",3),(32,18,"fine",5),(29,13,"fine",5),(27,10,"fine",5)),
 "GJ": _zone("November to February", (28,13,"fine",5),(31,15,"fine",5),(36,20,"hot",3),(40,24,"hot",2),(42,27,"hot",1),(38,27,"hot",2),(33,26,"rain",2),(32,25,"rain",3),(34,24,"rain",3),(36,21,"fine",4),(33,17,"fine",5),(29,14,"fine",5)),
 "IS": _zone("November to April", (30,23,"fine",5),(31,23,"fine",5),(32,24,"fine",5),(33,25,"fine",4),(32,25,"rain",2),(30,25,"rain",1),(30,24,"rain",1),(30,24,"rain",1),(30,24,"rain",2),(30,24,"rain",3),(30,24,"fine",4),(30,23,"fine",5)),
}

# What to look for at lunch and dinner, by state. General knowledge, not specific restaurants.
STATE_FOOD = {
 "Andhra Pradesh": "Andhra meals with pappu and gongura, pesarattu and spicy biryani", "Arunachal Pradesh": "thukpa, momos and bamboo-shoot dishes",
 "Assam": "an Assamese thali with masor tenga, pitha and local tea", "Bihar": "litti chokha, sattu paratha and khaja", "Chhattisgarh": "chila, fara and a local thali",
 "Goa": "fish curry rice, xacuti and bebinca", "Gujarat": "a Gujarati thali, dhokla, khandvi and fafda-jalebi", "Haryana": "bajra roti, kadhi and fresh lassi",
 "Himachal Pradesh": "siddu, a Himachali dham and trout", "Jharkhand": "dhuska, litti and a local thali", "Karnataka": "masala dosa, bisi bele bath and filter coffee",
 "Kerala": "a sadya on banana leaf, appam with stew and Malabar parotta", "Madhya Pradesh": "poha-jalebi, dal bafla and bhutte ka kees",
 "Maharashtra": "misal pav, vada pav and a Maharashtrian thali", "Manipur": "eromba, kangshoi and black rice kheer", "Meghalaya": "jadoh, tungrymbai and local tea",
 "Mizoram": "bai, bamboo-shoot dishes and sticky rice", "Nagaland": "smoked dishes with bamboo shoot and sticky rice", "Odisha": "dalma, pakhala, chhena poda and temple mahaprasad",
 "Punjab": "kulcha-chole, sarson da saag with makki roti and lassi", "Rajasthan": "dal baati churma, kachori and a Rajasthani thali", "Sikkim": "momos, thukpa and gundruk soup",
 "Tamil Nadu": "idli, dosa, a banana-leaf meal and filter coffee", "Telangana": "Hyderabadi biryani, haleem and Irani chai", "Tripura": "mui borok dishes, bamboo-shoot curry and local fish",
 "Uttar Pradesh": "chaat, kebabs, kachori-sabzi and petha", "Uttarakhand": "kafuli, aloo ke gutke and bal mithai", "West Bengal": "fish curry rice, kathi rolls, mishti doi and rosogolla",
 "Delhi": "chaat, chole bhature, kebabs and parathas", "Jammu and Kashmir": "wazwan dishes, rogan josh, kahwa and rajma chawal", "Ladakh": "thukpa, momos, skyu and butter tea",
 "Puducherry": "Creole and Tamil dishes, crepes and filter coffee", "Andaman and Nicobar Islands": "grilled seafood, fish curry and coconut water", "Chandigarh": "butter chicken, chole kulche and lassi",
 "Lakshadweep": "tuna dishes, coconut curries and fresh seafood", "Dadra and Nagar Haveli and Daman and Diu": "seafood, Gujarati snacks and Portuguese-style dishes",
}

UNION_TERRITORIES = ["Delhi", "Jammu and Kashmir", "Ladakh", "Chandigarh", "Puducherry", "Andaman and Nicobar Islands", "Lakshadweep", "Dadra and Nagar Haveli and Daman and Diu"]


def build(taken=()):
    """Returns (states {state: [city]}, catalogue {city: [row tuples in ROW_KEYS order]}, zone_of {city: zone}).
    `taken` holds place names already used; a repeated name gets its city added, because the app looks places up by name."""
    seen, states, catalogue, zone_of = set(taken), {}, {}, {}
    for part in (india_a.DATA, india_b.DATA, india_c.DATA):
        for state, cities in part.items():
            for key, block in cities.items():
                city, zone = key.split("|")
                rows = []
                for line in filter(None, (x.strip() for x in block.splitlines())):
                    f = line.split("|")
                    name, kind, lat, lng, pop = f[0], f[1], float(f[2]), float(f[3]), int(f[4])
                    cat, emoji, mins, peak, op, cl, win, tags, steep, indoor, pin, pfor, queue, feel, tip, parking, etq = KINDS[kind]
                    closed = int(f[5][1:]) if len(f) > 5 else (0 if kind == "museum" else -1)
                    if name in seen:
                        name = f"{name}, {city}"
                    assert name not in seen and len(name) <= 120 and "'" not in name and '"' not in name, name
                    seen.add(name)
                    rows.append((name, cat, lat, lng, pop, mins, peak, op, cl, win, tags, steep, indoor, pin, pfor, closed,
                                 queue if pop >= 85 else queue // 2, emoji, feel, tip, parking, etq, 1 if pop < 65 else 0, None))
                assert "'" not in city and city not in catalogue, city
                states.setdefault(state, []).append(city); catalogue[city] = rows; zone_of[city] = zone
    return states, catalogue, zone_of
