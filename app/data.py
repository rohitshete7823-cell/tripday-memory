"""Seed content. All prices, hours, events and contacts are SAMPLE data: verify before launch."""
from . import india
from .models import Place

# name, category, lat, lng, popularity, mins, peak, open, close, window, tags, steep, indoor,
# price_in, price_foreign, closed_weekday(Mon=0, -1 none), queue, emoji, feel, tip, parking, etiquette, local, added
_ROWS = [
 ("Amber Fort","Fort",26.9855,75.8513,95,150,12,6,17.5,"sun","History,Views",1,0,100,500,-1,45,"🏰","Golden walls at first light, before the crowds arrive.","Reach by 8 AM and walk down the old stairs instead of queueing for the jeep.","Parking at the fort base fills by 10 AM.","Photos are fine outside. Tripods and drones need permission. Agree a guide fee before the tour starts.",0,None),
 ("Hawa Mahal","Palace facade",26.9239,75.8267,92,45,11,9,17,"day","History",0,0,50,200,-1,20,"🌸","The pink honeycomb wall glows warm in the morning and lights up at night.","The best photo is from the café across the road, not from the entrance.","No parking. Use the Jantar Mantar lot and walk.","Photos are best from the street. Bargain politely with the souvenir sellers across the road.",0,None),
 ("City Palace","Museum palace",26.9258,75.8237,88,90,13,9.5,17,"day","History",0,1,200,700,-1,25,"👑","Walk courtyards where the royal family still lives.","Buy the combined ticket with Jantar Mantar to skip a second queue.","Paid parking near the gate.","Camera tickets apply in some galleries. Confirm a guide price first.",0,None),
 ("Jantar Mantar","Observatory",26.9247,75.8246,80,60,12,9,16.5,"day","History",0,0,50,200,-1,15,"🔭","Giant stone instruments that tell time by the sun.","Visit near noon to read the sundials accurately.","Shares a lot with City Palace.","An audio guide helps you understand the instruments.",0,None),
 ("Nahargarh Fort","Hill fort",26.9373,75.8155,84,90,17,10,22,"nt","Views",1,0,50,200,-1,10,"🌇","Sunset fades into a sea of city lights.","Locals come for sunset and snacks at the rooftop café.","Small lot at the top, full at sunset.","Keep noise low after sunset and carry your litter out.",0,None),
 ("Jal Mahal","Lake palace",26.9644,75.8461,70,30,17,6,20,"sun","Views",0,0,0,0,-1,0,"🪷","A palace floating on the lake, still and quiet at dawn.","Viewed from the road only. A short stop, best in the golden hour.","Roadside bays only. A short stop.","Do not climb the barricades for photos.",0,None),
 ("Albert Hall Museum","Museum",26.9118,75.8190,72,60,13,10,22,"nt","History",0,1,40,300,4,15,"🏛️","Lit up in the evening like something from a storybook.","Open until late on some evenings. The building looks best lit up.","Parking in Ram Niwas Garden.","Photos are usually fine, but flash is not.",0,None),
 ("Panna Meena ka Kund","Stepwell",26.9880,75.8531,60,30,15,6,18,"day","History",1,0,0,0,-1,0,"🪜","Geometric steps and almost no one around.","A quiet stepwell near Amber that most tour buses skip.","Park on the road near Amber.","",1,None),
 ("Galta Ji","Temple complex",26.9196,75.8681,65,60,11,5,18,"sun","Spiritual,Views",1,0,0,0,-1,0,"🐒","Temple pools at sunrise with playful monkeys.","Go early for the quiet and the sunrise light on the pools.","Park at the base. A short climb follows.","Remove shoes at shrines. Do not feed monkeys or carry loose food.",1,None),
 ("Birla Mandir","Temple",26.8927,75.8156,55,40,18,6,21,"nt","Spiritual",0,1,0,0,-1,0,"🪔","White marble glowing during the evening aarti.","Spotless marble, and the evening aarti is the highlight.","Free parking near the temple.","Leave shoes and leather at the counter. Ask before using a phone inside.",1,None),
 ("Masala Chowk","Street food",26.9172,75.8196,68,60,21,17,23.5,"nt","Food",0,0,0,0,-1,0,"🍢","Street food, kulfi and chai in one lively square.","Locals eat here after 9 PM. Try kachori, kulfi and chai in one lively square.","Take an auto or cab. Parking is limited.","Carry small cash. Tipping is not expected at stalls.",1,None),
 ("Johari Bazaar night walk","Market",26.9211,75.8271,66,75,20,17,22,"nt","Shopping,Food",0,0,0,0,-1,0,"💎","Bright shopfronts and chai stalls after dark.","Go after 8 PM when the day crowd thins. Jewellery shops glow and chai stalls stay open.","Park outside the old city and walk in.","Bargain with a smile and start near half the quoted price. Compare a few shops first.",1,None),
 ("Sunrise Deck (sample new spot)","Viewpoint",26.999,75.842,50,45,8,4,20,"sun","Views",0,0,0,0,-1,0,"🌄","A quiet viewpoint almost nobody has posted yet.","Newly opened viewpoint. Locals share it as the quiet alternative for sunrise.","Small lot at the entrance.","",1,"Added Oct 2026"),
]
_KEYS = ["name","category","lat","lng","popularity","visit_mins","peak_hour","open_hour","close_hour","window","tags","steep","indoor",
         "price_in","price_foreign","closed_weekday","queue_mins","emoji","feel","tip","parking","etiquette","is_local","added_label"]

_MH = {
 "Mumbai": [
  ("Gateway of India","Monument",18.9220,72.8347,95,45,17,0,24,"day","History,Views",0,0,0,0,-1,10,"🏛️","The harbour arch, busiest at sunset.","Early morning is calm and the light on the arch is soft.","No parking at the arch. Use the Colaba lots and walk.","Beware of touts selling boat rides or photos.",0,None),
  ("CSMT (Victoria Terminus)","Heritage station",18.9398,72.8355,82,40,10,0,24,"day","History",0,0,0,0,-1,0,"🚉","A Gothic Victorian station still in daily use.","View the facade from across the road and avoid rush hours.","No parking. Take a taxi or local train.","Do not photograph security staff. Mind your bag in crowds.",0,None),
  ("Chhatrapati Shivaji Maharaj Vastu Sangrahalaya","Museum",18.9269,72.8326,84,90,13,10.25,18,"day","History",0,1,100,1000,-1,10,"🏺","Art, history and natural history in one grand building.","Go after lunch when the galleries are calm.","Paid parking nearby. A taxi is easier.","Ask before photographing inside galleries.",0,None),
  ("Marine Drive","Waterfront",18.9432,72.8236,88,60,19,0,24,"nt","Views",0,0,0,0,-1,0,"🌆","The curve of lights known as the Queen's Necklace.","Walk from Nariman Point towards Girgaum Chowpatty at sunset.","Street parking is limited. Use a taxi.","Keep to the promenade. Avoid the sea wall in rough weather.",0,None),
  ("Elephanta Caves","Rock-cut caves",18.9633,72.9315,86,180,12,9,17,"day","History,Views",1,0,40,600,0,20,"🗿","Ancient temples carved into an island hill.","Take an early ferry from the Gateway of India. Closed on Mondays.","Parking is near the Gateway of India ferry area.","Monkeys live on the island. Keep food out of sight.",0,None),
  ("Haji Ali Dargah","Dargah",18.9827,72.8089,78,45,18,5.5,22,"nt","Spiritual,Views",0,0,0,0,-1,0,"🕌","A white shrine reached by a causeway into the sea.","Visit at low tide when the causeway is open, and stay for the evening lights.","Limited parking. A taxi is easier.","Dress modestly and cover your head. Remove shoes.",0,None),
  ("Colaba Causeway","Street market",18.9150,72.8260,72,75,17,10,23,"nt","Shopping,Food",0,0,0,0,-1,0,"🛍️","Bargain-hunting and cafés on a busy shopping street.","Bargain politely and start at about half the quoted price.","Take a taxi or park at Colaba.","Keep bags zipped. Compare prices before buying.",1,None),
  ("Juhu Beach","Beach and street food",19.0988,72.8267,70,75,19,6,23,"nt","Food,Views",0,0,0,0,-1,0,"🍢","Sunset, pav bhaji and kulfi by the sea.","Try pani puri and bhel at the stalls after sunset.","Roadside parking is limited on weekends.","Avoid swimming. Currents are strong.",1,None),
  ("Sassoon Dock at sunrise","Fish market and dock",18.9172,72.8199,52,45,6,4,10,"sun","Views",0,0,0,0,-1,0,"🐟","Fishing boats and gulls in the early light.","Arrive by 5:30 AM. Wear shoes you do not mind getting dirty.","Take a taxi. Parking is difficult.","Ask before photographing people at work.",1,None),
 ],
 "Pune": [
  ("Shaniwar Wada","Fort ruins",18.5195,73.8553,90,60,11,8,18,"day","History",0,0,25,300,-1,15,"🏰","Peshwa-era fort walls and a famous evening light show.","The evening light and sound show tells its history. Book ahead.","Paid parking near the gate.","Photos are fine. Dress modestly.",0,None),
  ("Aga Khan Palace","Palace and memorial",18.5524,73.9016,86,75,12,9,17.5,"day","History",0,1,25,300,-1,10,"🏯","A quiet palace garden tied to Gandhi's years of detention.","Go in the morning for calm and shade.","Free parking at the gate.","Keep voices low. No food inside.",0,None),
  ("Sinhagad Fort","Hill fort",18.3663,73.7558,88,150,7,5,18,"sun","History,Views",1,0,0,0,-1,20,"⛰️","A sunrise climb with misty valleys and hot bhajiyas at the top.","Start by 6 AM. Weekends are crowded. Try the kanda bhaji and curd at the top.","Parking at the base. A steep climb or short drive follows.","Carry water. Take care on wet rocks. Do not litter.",0,None),
  ("Dagdusheth Halwai Ganpati Temple","Temple",18.5164,73.8561,87,40,19,6,23,"nt","Spiritual",0,1,0,0,-1,30,"🪔","A much-loved Ganesh temple glowing in the evening.","Evenings are busy. Weekday mornings are calmer.","Park on the Laxmi Road side or take an auto.","Remove shoes. Dress modestly. Follow temple staff instructions.",0,None),
  ("Pataleshwar Cave Temple","Rock-cut temple",18.5276,73.8490,66,30,11,8,18,"day","History",0,0,0,0,-1,0,"🗿","An 8th-century rock-cut shrine hidden on a busy street.","Quiet in the morning. Combine it with a walk down Jangali Maharaj Road.","Roadside parking only.","Remove shoes. Be quiet inside.",1,None),
  ("Parvati Hill","Hill temples",18.4974,73.8426,70,60,6,5,21,"sun","Views,Spiritual",1,0,5,5,-1,0,"🌅","Around 100 steps up for a sunrise view over the city.","Go at dawn. Locals jog and pray here.","Parking at the base.","Cover shoulders at the temples. Keep litter in your bag.",1,None),
  ("Dr. Dinkar G. Kelkar Museum","Museum",18.5111,73.8559,74,75,14,10,17.5,"day","History",0,1,60,200,-1,0,"🏺","Thousands of everyday objects collected by one man.","Go after lunch when it is cool and quiet.","Roadside parking on Bajirao Road.","Some galleries do not allow photos. Ask first.",0,None),
  ("Koregaon Park cafés","Cafés and food",18.5362,73.8939,68,90,21,17,24,"nt","Food",0,0,0,0,-1,0,"☕","Tree-lined lanes with bakeries and live music.","Try a misal pav breakfast nearby, then a late café evening.","Street parking is tight on weekends.","Tip about 10% where service is not added.",1,None),
  ("Tulshibaug and Laxmi Road","Market",18.5148,73.8566,70,75,18,10,21,"day","Shopping",0,0,0,0,-1,0,"🛍️","Colourful stalls selling sarees, utensils and flowers.","Go before noon or after 5 PM to avoid the worst crowds.","Park outside and walk.","Bargain politely. Keep bags in front.",1,None),
 ],
 "Nashik": [
  ("Trimbakeshwar Temple","Jyotirlinga temple",19.9322,73.5309,86,120,8,5.5,21,"day","Spiritual",0,1,0,0,-1,60,"🛕","One of the twelve Jyotirlingas, set below the Brahmagiri hills.","Weekday mornings are calmer than Mondays and festival days.","Parking at the town entrance. Walk the last stretch.","Follow temple staff instructions on dress and phones.",0,None),
  ("Pandavleni Caves","Buddhist caves",19.9422,73.7574,75,90,11,8,18,"day","History",1,0,25,300,-1,10,"🗿","Ancient Buddhist caves with views over the plains.","About 200 steps up. Go early to avoid the heat.","Parking at the base.","Remove shoes at cave shrines. Do not touch carvings.",0,None),
  ("Ramkund and Godavari aarti","River ghat",19.9987,73.7898,82,60,19,5,22,"nt","Spiritual",0,0,0,0,-1,0,"🪔","Evening lamps and chanting on the Godavari ghats.","The evening aarti is best on a clear evening.","Park near Panchavati and walk.","Remove shoes near the ghat. Ask before photographing worshippers.",0,None),
  ("Sula Vineyards","Winery",20.0100,73.6540,80,120,17,11,22,"nt","Food,Views",0,0,0,0,-1,10,"🍇","Vines, tastings and sunset on the terrace.","Book a tour and tasting ahead. Go late afternoon for sunset.","Free parking at the estate.","Follow local alcohol laws and the legal age. Arrange a driver.",0,None),
  ("Anjaneri Hill","Trek",19.9400,73.5760,62,180,7,5,17,"sun","Views",1,0,0,0,-1,0,"🥾","A sunrise trek with big skies and green plateaus.","Start before 6 AM. Carry water. Avoid it after heavy rain.","Parking at the village base.","Take litter home. Wear shoes with good grip.",1,None),
  ("Kalaram Temple","Temple",20.0050,73.7916,70,40,10,5.5,21,"day","Spiritual",0,1,0,0,-1,10,"🛕","A black stone temple in Panchavati.","Go at 7 AM for the morning aarti.","Park near Panchavati.","Remove shoes. Dress modestly.",0,None),
 ],
 "Chhatrapati Sambhajinagar": [
  ("Ellora Caves","Rock-cut caves",20.0268,75.1779,97,240,11,6,18,"day","History,Spiritual",0,0,40,600,1,30,"🗿","The Kailasa temple, carved from a single rock.","Go early and see Cave 16 (Kailasa) before the tour groups. Closed on Tuesdays.","Parking at the entrance.","Remove shoes in some shrines. Do not touch carvings.",0,None),
  ("Ajanta Caves","Painted caves",20.5519,75.7033,95,240,11,9,17,"day","History",1,0,40,600,0,40,"🎨","Ancient Buddhist paintings in a horseshoe gorge.","About 100 km away, so plan a full day. Closed on Mondays.","Park at the visitor centre and take the shuttle.","No flash photography. Lighting inside is dim.",0,None),
  ("Bibi Ka Maqbara","Mughal tomb",19.9016,75.3200,88,60,16,8,18,"day","History",0,0,25,300,-1,10,"🕌","The Taj-like tomb known as the poor man's Taj.","Late afternoon light is best. Avoid the midday heat.","Parking near the gate.","Dress modestly. Keep off the grass.",0,None),
  ("Daulatabad Fort","Hill fort",19.9425,75.2132,86,120,9,6,18,"day","History,Views",1,0,25,300,-1,10,"🏰","A fort with a dark maze passage and long views.","Carry a torch or phone light for the dark passage. Go early.","Parking inside the gate.","Do not enter the dark passage without light or a guide. Watch for bats.",0,None),
  ("Grishneshwar Temple","Jyotirlinga temple",20.0243,75.1710,80,45,9,5.5,21,"day","Spiritual",0,1,0,0,-1,25,"🛕","A small, old Shiva temple next to Ellora.","Visit before or after Ellora. Follow temple staff instructions on dress.","Parking near the entrance.","Dress traditionally. Phones may be restricted inside.",0,None),
  ("Panchakki","Water mill",19.9000,75.3211,65,40,16,8,18,"day","History",0,0,10,100,-1,0,"⚙️","A 17th-century water-powered flour mill.","Combine it with Bibi Ka Maqbara in one half-day.","Roadside parking.","Keep quiet in the shrine area.",1,None),
 ],
}


def apply_checked_facts(db):
    """Write verified and corrected facts (app/verified.py) onto the places table. Safe to run at every start-up."""
    from . import verified as v
    facts = {k: (dict(f), True) for k, f in v.VERIFIED.items()}
    for k, f in v.CORRECTED.items():
        facts.setdefault(k, (dict(f), False))
    keys = set(facts) | set(v.ALERTS) | set(v.SEASONAL)
    for p in db.query(Place).all():
        k = (p.city, p.name)
        if k not in keys:
            if p.verified_on or p.alert or p.closed_months:  # an entry was removed from verified.py
                p.verified_on = p.source = p.alert = p.alert_until = p.closed_months = ""
            continue
        f, is_verified = facts.get(k, ({}, False))
        for field, value in f.items():
            if field != "source":
                setattr(p, field, value)
        p.verified_on, p.source = (v.CHECKED, f.get("source", "")) if is_verified else ("", "")
        p.alert_until, p.alert = v.ALERTS.get(k, ("", ""))
        months, text = v.SEASONAL.get(k, (set(), ""))
        p.closed_months = ",".join(str(m) for m in sorted(months))
        if text:
            p.note = (f.get("note", "") + " " + text).strip()
    db.commit()


def seed_places(db):
    """Adds the places of any city that has none yet, so existing databases pick up new cities."""
    have = {c for (c,) in db.query(Place.city).distinct()}
    catalogue = CATALOGUE
    for city, rows in catalogue.items():
        if city in have:
            continue
        for r in rows:
            d = dict(zip(_KEYS, r))
            d["steep"], d["indoor"], d["is_local"] = bool(d["steep"]), bool(d["indoor"]), bool(d["is_local"])
            db.add(Place(city=city, **d))
    db.commit()


# Hand-written cities first, then the all-India catalogue (app/india.py). States A-Z, then union territories.
_IN_STATES, _IN_ROWS, _IN_ZONE = india.build({r[0] for rows in [_ROWS, *_MH.values()] for r in rows})
CATALOGUE = {"Jaipur": _ROWS, **_MH, **_IN_ROWS}
_ST = {"Rajasthan": ["Jaipur"], "Maharashtra": ["Mumbai", "Pune", "Nashik", "Chhatrapati Sambhajinagar"]}
for _s, _cs in _IN_STATES.items():
    _ST.setdefault(_s, []).extend(_cs)
STATES = {s: _ST[s] for s in sorted(_ST, key=lambda s: (s in india.UNION_TERRITORIES, s))}
STATE_OF = {c: s for s, cs in STATES.items() for c in cs}
STATE_FOOD = india.STATE_FOOD
# (city, city): (road km, typical car hours, options). SAMPLE values: verify before launch.
TRANSFERS = {("Mumbai", "Pune"): (150, 3.5, "Car, bus or train"), ("Pune", "Nashik"): (210, 4.5, "Car or bus"),
 ("Mumbai", "Nashik"): (170, 3.5, "Car, bus or train"), ("Nashik", "Chhatrapati Sambhajinagar"): (200, 4.0, "Car or bus"),
 ("Pune", "Chhatrapati Sambhajinagar"): (235, 5.0, "Car or bus"), ("Mumbai", "Chhatrapati Sambhajinagar"): (335, 7.0, "Train or car")}

# Typical monthly climate (index 0 = Jan): high C, low C, kind, season score 1-5, note
_JAIPUR = [(22,8,"cold",4,"Cool days, cold nights, morning fog."),(25,11,"fine",5,"Mild and clear."),(32,17,"fine",4,"Warm and dry."),
 (38,23,"hot",2,"Hot afternoons."),(41,27,"hot",1,"Extreme heat."),(39,28,"hot",1,"Hot and humid before the monsoon."),
 (33,26,"rain",2,"Monsoon with heavy showers."),(31,25,"rain",2,"Monsoon, cloudy skies and heavy showers."),
 (32,24,"rain",3,"Rain easing, still humid."),(34,19,"fine",5,"Dry, sunny, warm days."),(28,13,"fine",5,"Pleasant and sunny."),(23,9,"cold",5,"Sunny days, cold nights.")]
WEATHER_TIPS = {"rain":"Expect cloud and heavy showers. Do outdoor sights in the morning and museums when it pours. Stone steps get slippery.",
 "hot":"Do outdoor sights by 9 AM, rest from 12 to 4 PM and drink water often.","cold":"Mornings are chilly. Start a little later and wear layers.",
 "fine":"Clear skies, so mornings and sunsets are great for photos."}

# (name, start month*100+day, end month*100+day, text). Dates move each year: confirm with locals.
EVENTS = [("Makar Sankranti kite day",114,114,"Rooftops fill with kites from morning. Watch for loose kite strings."),
 ("Jaipur Literature Festival",121,125,"Hotels nearby fill up fast and roads get crowded."),
 ("Diwali",1106,1110,"Markets glow at night. Some shops close on Diwali day and traffic near the markets is heavy."),
 ("Pushkar Camel Fair",1115,1124,"About 2.5 hours from Jaipur. A popular day trip, so book transport early.")]

FOOD = [("LMB (Laxmi Misthan Bhandar)",26.9209,75.8272,["veg","jain"],"Pyaaz kachori, ghewar and a thali"),
 ("Rawat Mishthan Bhandar",26.9215,75.794,["veg"],"Famous pyaaz and mawa kachori"),
 ("Handi Restaurant",26.919,75.81,["nonveg"],"Laal maas and kebabs"),
 ("Masala Chowk",26.9172,75.8196,["veg"],"Street food and kulfi")]
STAY = [("Bani Park",26.933,75.79,"Quiet, good value, many homestays"),("C-Scheme",26.905,75.8,"Central, with cafes and easy cabs"),
 ("Pink City (old city)",26.925,75.825,"Walk to the bazaars, noisy at night"),("Amer side",26.98,75.85,"Heritage stays near Amber Fort")]

SAFETY = {
 "emergency": [("112","National emergency"),("100","Police"),("108","Ambulance"),("1091","Women helpline"),("1363","Tourist helpline")],
 "hospitals": [("SMS Hospital, Jaipur",26.9055,75.8185),("Fortis Escorts Hospital, Jaipur",26.853,75.807),("JJ Hospital, Mumbai",18.9633,72.8330),("Sassoon General Hospital, Pune",18.5276,73.8737),("Civil Hospital, Nashik",19.9981,73.7870),("Government Medical College and Hospital, Chhatrapati Sambhajinagar",19.8838,75.3331)],
 "police": [("Kotwali Police Station, Jaipur",26.9235,75.827),("Gandhi Nagar Police Station, Jaipur",26.8895,75.8035),("Colaba Police Station, Mumbai",18.9159,72.8258),("Shivajinagar Police Station, Pune",18.5300,73.8480),("Sarkarwada Police Station, Nashik",20.0020,73.7890),("City Chowk Police Station, Chhatrapati Sambhajinagar",19.8960,75.3200)],
 "scams": ["A driver says your sight is closed and offers a shop or gem stop. Check the official site.",
  "Unofficial guides at fort gates quote high prices. Hire licensed guides at the ticket counter.",
  "Gem or carpet shops promising export discounts. Avoid buying to resell.","Free henna or a bracelet, then a demand for money. Politely decline."],
 "women": ["Share your live location with someone you trust","Prefer app cabs or prepaid autos after dark","Stay on lit, busy streets at night markets","Call 1091 or 112 if you feel unsafe"],
 "visitor": ["Plug and power: India uses plug types C, D and M at 230 V. Bring an adapter.","Water: drink bottled or filtered water only.",
  "Tipping: about 10% in restaurants without a service charge.","Visa: apply through the official Indian government e-visa site.",
  "SIM: tourist SIMs need your passport and a photo.","Entry prices: many monuments charge foreign visitors a higher rate. Carry ID.",
  "Health: ask your doctor about vaccines and carry travel insurance.","Dress: cover shoulders and knees at temples."],
 "embassies": {"United States":("US Embassy, New Delhi","travel.state.gov"),"United Kingdom":("British High Commission, New Delhi","gov.uk/foreign-travel-advice"),
  "Canada":("High Commission of Canada, New Delhi","travel.gc.ca"),"Australia":("Australian High Commission, New Delhi","smartraveller.gov.au"),
  "Germany":("German Embassy, New Delhi","auswaertiges-amt.de"),"France":("Embassy of France, New Delhi","diplomatie.gouv.fr"),
  "Spain":("Embassy of Spain, New Delhi","exteriores.gob.es")},
}
NEXT_TRIP = {"History":"Jodhpur or Udaipur for more forts and palaces","Spiritual":"Pushkar or Varanasi for temples and ghats",
 "Views":"Udaipur or Manali for lakes and mountain views","Food":"Amritsar or Lucknow for street food trails","Shopping":"Jodhpur bazaars for textiles and handicrafts"}

_MUMBAI = [(31,19,"fine",5,"Warm, dry and pleasant."),(32,20,"fine",5,"Warm, dry and pleasant."),(33,23,"hot",3,"Getting hot and humid."),(33,26,"hot",2,"Hot and humid."),
 (34,28,"hot",2,"Hot and very humid before the monsoon."),(33,27,"rain",1,"The monsoon arrives with heavy rain."),(30,26,"rain",1,"Very heavy monsoon rain."),(30,25,"rain",1,"Heavy monsoon rain."),
 (31,25,"rain",2,"Rain easing, still humid."),(33,24,"hot",3,"Warm and humid, with showers early in the month."),(33,22,"fine",5,"Warm, dry and pleasant."),(32,20,"fine",5,"Warm, dry and pleasant.")]
_PUNE = [(29,12,"cold",5,"Sunny days, cool nights."),(31,13,"fine",5,"Warm days, cool nights."),(35,17,"hot",3,"Hot afternoons."),(38,21,"hot",2,"Hot afternoons."),
 (36,22,"hot",2,"Hot, with pre-monsoon storms."),(31,22,"rain",3,"The monsoon begins and the hills turn green."),(28,21,"rain",4,"Rainy, misty and green."),(28,21,"rain",4,"Rainy, misty and green."),
 (29,20,"rain",4,"Showers and green hills."),(31,18,"fine",5,"Warm days, pleasant evenings."),(30,14,"fine",5,"Sunny with cool evenings."),(29,11,"cold",5,"Sunny days, cold mornings.")]
_SAMBHAJINAGAR = [(29,13,"fine",5,"Warm days, cool nights."),(32,15,"fine",5,"Warm days, cool nights."),(36,19,"hot",3,"Hot afternoons."),(39,23,"hot",2,"Very hot."),
 (40,25,"hot",1,"Extreme heat."),(34,24,"rain",2,"Monsoon showers and humidity."),(29,22,"rain",3,"Rainy and green."),(28,22,"rain",3,"Rainy and green."),
 (30,22,"rain",3,"Showers easing."),(32,19,"fine",5,"Pleasant."),(30,15,"fine",5,"Pleasant."),(28,12,"cold",5,"Sunny days, cool nights.")]
CLIMATE = {"Jaipur": _JAIPUR, "Mumbai": _MUMBAI, "Pune": _PUNE, "Nashik": _PUNE, "Chhatrapati Sambhajinagar": _SAMBHAJINAGAR}
BEST_MONTHS = {"Jaipur": "October to March", "Mumbai": "November to February", "Pune": "October to February, or July to September for green hills",
 "Nashik": "October to February", "Chhatrapati Sambhajinagar": "October to February"}
EVENT_CITIES = {"Makar Sankranti kite day": ["Jaipur"], "Jaipur Literature Festival": ["Jaipur"], "Pushkar Camel Fair": ["Jaipur"], "Ganesh Chaturthi": ["Mumbai", "Pune", "Nashik"]}
EVENTS.append(("Ganesh Chaturthi", 914, 925, "Huge crowds, processions and road closures. Book hotels and transport early."))
for _c, _z in _IN_ZONE.items():
    BEST_MONTHS[_c], CLIMATE[_c] = india.ZONES[_z]
# A few regional festivals. Dates move each year: confirm locally.
EVENTS += [("Pongal", 114, 117, "Harvest festival. Some shops and offices close, and temples are busy."),
 ("Rann Utsav", 1101, 1231, "Tent city and cultural evenings at the White Rann. Book stays early."),
 ("Hornbill Festival", 1201, 1210, "Naga tribes gather at Kisama. Rooms in Kohima sell out months ahead."),
 ("Durga Puja", 1010, 1014, "Pandals, lights and all-night crowds. Traffic is slow and many offices close."),
 ("Mysuru Dasara", 1010, 1020, "The palace is lit every evening and the last day has a grand procession. Book early."),
 ("Onam", 825, 905, "Flower carpets, feasts and boat races. Some businesses close on the main day."),
 ("Hemis Festival", 625, 626, "Masked dances at Hemis Monastery. Arrive early for a place in the courtyard."),
 ("Holi in Braj", 301, 310, "Colour is thrown everywhere for days. Protect cameras and wear old clothes.")]
EVENT_CITIES.update({"Pongal": STATES["Tamil Nadu"], "Rann Utsav": ["Kutch (Bhuj)"], "Hornbill Festival": ["Kohima"],
 "Durga Puja": STATES["West Bengal"], "Mysuru Dasara": ["Mysuru"], "Onam": STATES["Kerala"], "Hemis Festival": ["Leh"], "Holi in Braj": ["Mathura and Vrindavan"]})


def events_for(city, key):
    return [(n, t) for n, a, b, t in EVENTS if a <= key <= b and (n not in EVENT_CITIES or city in EVENT_CITIES[n])]


def climate_for(city, month):  # month 1-12
    return CLIMATE.get(city, _JAIPUR)[month - 1]
