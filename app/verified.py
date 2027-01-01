"""Checked place facts that override the typical values in the catalogue.

VERIFIED   confirmed on the place's official website: the app shows a "Verified <month year>" badge and the source.
CORRECTED  updated from several consistent recent reports, when the official page could not be read: no badge.
ALERTS     temporary notices shown until their end date.

Each entry is keyed by (city, place name). Fields that can be set: open_hour, close_hour (24 h clock, 17.5 = 5:30 PM),
closed_weekday (Mon=0 ... Sun=6, -1 = open every day), price_in, price_foreign (INR, adult), window (sun | day | nt),
peak_hour, plus note (shown to visitors) and source (URL). Re-check entries at least once a year.
"""
CHECKED = "2027-01-01"

VERIFIED = {
    ("Agra", "Taj Mahal"): dict(open_hour=6, close_hour=17.5, closed_weekday=4, price_in=50, price_foreign=1100,
        note="Closed on Fridays. Opens 30 minutes before sunrise and closes 30 minutes before sunset. Entry to the main mausoleum is ₹200 extra (optional). Free for children under 15. Online tickets are ₹5 (Indian) or ₹50 (foreign) cheaper.",
        source="https://tajmahal.gov.in/ticketing.aspx"),
    ("Agra", "Agra Fort"): dict(open_hour=6, close_hour=18, closed_weekday=-1, price_in=50, price_foreign=650,
        note="Open sunrise to sunset. On Fridays ₹40 (Indian) and ₹600 (foreign). Free for children under 15.",
        source="https://tajmahal.gov.in/agrafort.aspx"),
    ("Agra", "Fatehpur Sikri"): dict(open_hour=6, close_hour=18, closed_weekday=-1, price_in=50, price_foreign=610,
        note="Open sunrise to sunset. SAARC and BIMSTEC visitors pay the Indian rate.",
        source="https://tajmahal.gov.in/fatehpur-sikri.aspx"),
    ("Agra", "Itimad-ud-Daulah"): dict(open_hour=6, close_hour=18, closed_weekday=-1, price_in=30, price_foreign=310,
        note="Open sunrise to sunset. On Fridays ₹25 (Indian) and ₹300 (foreign).",
        source="https://tajmahal.gov.in/ticketing.aspx"),
    ("Agra", "Mehtab Bagh sunset view"): dict(open_hour=6, close_hour=18, closed_weekday=-1, price_in=25, price_foreign=300, window="day", peak_hour=17,
        note="The garden closes at sunset, so arrive in the late afternoon for the view of the Taj across the river.",
        source="https://tajmahal.gov.in/ticketing.aspx"),
    ("Mumbai", "Chhatrapati Shivaji Maharaj Vastu Sangrahalaya"): dict(open_hour=10.25, close_hour=18, closed_weekday=-1, price_in=200, price_foreign=700,
        note="Open daily 10:15 AM to 6 PM; the ticket counter closes at 5:45 PM. Closed on 26 Jan, 1 May, 15 Aug and 2 Oct. Children 5–15: ₹40 (Indian).",
        source="https://www.csmvs.in/visit-us.html"),
    ("New Delhi", "Akshardham Temple"): dict(open_hour=10, close_hour=20, closed_weekday=0, price_in=0, price_foreign=0,
        note="Closed on Mondays. First entry 10 AM, last entry 6:30 PM. The mandir is free; exhibitions cost ₹260 for adults. Aarti at 10:30 AM and 6 PM.",
        source="https://akshardham.com/visitor-info/"),
    ("Amritsar", "Partition Museum"): dict(open_hour=10, close_hour=18, closed_weekday=0, price_in=10, price_foreign=250,
        note="Closed on Mondays and on 26 Jan, 15 Aug and 2 Oct. Free for children 5 and under.",
        source="https://www.partitionmuseum.org/visit-the-museum-5"),
    ("Udaipur", "City Palace, Udaipur"): dict(open_hour=9, close_hour=21, closed_weekday=-1, price_in=400, price_foreign=400,
        note="Open daily 9 AM to 9 PM; ticket sales close at 8 PM. Children 5–18: ₹150. Seniors over 60: ₹250.",
        source="https://citypalacemuseum.org/planyourvisit"),
    ("Varanasi", "Kashi Vishwanath Temple"): dict(open_hour=3, close_hour=23, closed_weekday=-1, price_in=0, price_foreign=0,
        note="Opens around 2:45 AM for Mangala Aarti and closes after Shayan Aarti at 11 PM. Darshan is free; Sugam Darshan and aarti tickets are paid. Timings change on festivals and eclipses.",
        source="https://shrikashivishwanath.org/general/daily_schedule"),
}

CORRECTED = {
    ("Old Delhi", "Red Fort"): dict(open_hour=9.5, close_hour=16.5, closed_weekday=-1,
        note="Now open on Mondays too (ASI order, February 2026)."),
    ("Jaipur", "Amber Fort"): dict(open_hour=8, close_hour=17.5, price_in=200, price_foreign=1000,
        note="Fees rose from 1 January 2026. A Rajasthan 10-day pass for department-run sites is also sold."),
    ("Jaipur", "Hawa Mahal"): dict(price_in=100, price_foreign=600, note="Fees rose from 1 January 2026."),
    ("Jaipur", "Jantar Mantar"): dict(price_in=100, price_foreign=600, note="Fees rose from 1 January 2026."),
    ("Jaipur", "Nahargarh Fort"): dict(price_in=100, price_foreign=600, note="Fees rose from 1 January 2026."),
    ("Jaipur", "Albert Hall Museum"): dict(price_in=100, price_foreign=600, note="Fees rose from 1 January 2026."),
    ("Amritsar", "Golden Temple (Sri Harmandir Sahib)"): dict(open_hour=0, close_hour=24,
        note="Open day and night. Early morning and late evening are the calmest. Free langar is served all day."),
    ("New Delhi", "National Museum"): dict(open_hour=10, close_hour=18, closed_weekday=0,
        note="Closed on Mondays and national holidays."),
}

_BIENNALE = ("During the India Biennale, some Delhi ASI monuments sell only the Biennale pass (₹100 a day) instead of normal tickets, "
             "and rules differ between sites. Check asi.paygov.org.in before you go.")
ALERTS = {
    ("Old Delhi", "Red Fort"): ("2027-03-21", _BIENNALE),
    ("New Delhi", "Qutub Minar"): ("2027-03-21", _BIENNALE),
    ("New Delhi", "Humayuns Tomb"): ("2027-03-21", _BIENNALE),
    ("New Delhi", "National Museum"): ("2027-03-21", "Ticket prices are revised during the India Biennale. Check the museum's website before you go."),
}
