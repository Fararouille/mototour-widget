"""Idempotent demo seed for the Mototour database.

Inserts a rich set of example tour programs with their motorcycles, stops,
hotels, activities and departure dates. Safe to re-run: existing programs
(by slug) are left untouched.

Run:  venv\\Scripts\\python.exe seed_demo.py
"""

import sqlite3
import random
from datetime import date, timedelta

from app.database import SQLiteDatabase

DB_PATH = "mototour.db"


def iso(d: date) -> str:
    return d.isoformat()


def add_days(d: date, n: int) -> date:
    return d + timedelta(days=n)


# ---------------------------------------------------------------------------
# Demo content
# ---------------------------------------------------------------------------

PROGRAMS = [
    {
        "name": "Alps Mountain Tour",
        "slug": "alps-mountain",
        "package_code": "ALP",
        "description": "14 jours de cols mythiques à travers les Alpes suisses et françaises : Zermatt, Interlaken et Chamonix.",
        "duration_days": 14, "duration_nights": 13, "base_price": 2800,
        "stops": [
            ("Zermatt", 1, 5, [
                ("Alpine Lodge", 4, "Zermatt", 180),
                ("Grand Hotel Zermatt", 5, "Zermatt", 240),
                ("Le Cervin", 3, "Zermatt", 130),
            ]),
            ("Interlaken", 6, 10, [
                ("Grand Hotel Interlaken", 4, "Interlaken", 210),
                ("Brienzersee Romantik", 5, "Interlaken", 260),
            ]),
            ("Chamonix", 11, 13, [
                ("Le Refuge du Mont-Blanc", 3, "Chamonix", 150),
                ("Hôtel La Croix Blanche", 4, "Chamonix", 190),
            ]),
        ],
        "motorcycles": [
            ("BMW", "R1250GS", 2024, 1250, 110),
            ("KTM", "1290 Super Adventure", 2024, 1301, 120),
            ("Triumph", "Tiger 1200", 2023, 1160, 105),
        ],
        "activities": [
            ("Demi-journée au sommet du Gornergrat", "Chemin de fer panoramique au-dessus de Zermatt.", True, 0),
            ("Dîner de raclette d'altitude", "Fondue et raclette dans un chalet traditionnel.", False, 60),
            ("Visite guidée du glacier d'Aletsch", "Balade à pied le long du plus grand glacier des Alpes.", False, 75),
        ],
        "dates": [("2027-06-01", 6), ("2027-06-15", 8), ("2027-07-01", 10), ("2027-08-03", 7)],
    },
    {
        "name": "Dolomites Adventure",
        "slug": "dolomites-adventure",
        "package_code": "DOL",
        "description": "10 jours dans les Dolomites : cols vertigineux, vallées verdoyantes et cuisine de montagne.",
        "duration_days": 10, "duration_nights": 9, "base_price": 2200,
        "stops": [
            ("Bolzano", 1, 3, [
                ("Hotel Laurin", 4, "Bolzano", 170),
                ("Gardenahotel", 3, "Bolzano", 120),
            ]),
            ("Cortina d'Ampezzo", 4, 7, [
                ("Hotel de la Poste", 4, "Cortina", 200),
                ("Grand Hotel Savoia", 5, "Cortina", 280),
            ]),
            ("Merano", 8, 9, [
                ("Hotel Terme Merano", 4, "Merano", 185),
            ]),
        ],
        "motorcycles": [
            ("Ducati", "Multistrada V4", 2024, 1158, 130),
            ("Moto Guzzi", "V85 TT", 2023, 853, 95),
        ],
        "activities": [
            ("Passo Sella en boucle", "Boucle emblématique avec 3 cols en haute altitude.", True, 0),
            ("Dégustation de vins du Tyrol du Sud", "Cave familiale avec spécialités locales.", False, 45),
        ],
        "dates": [("2027-06-10", 8), ("2027-07-08", 9), ("2027-08-19", 6)],
    },
    {
        "name": "Cape Town to Namibia",
        "slug": "cape-namibia",
        "package_code": "CNAM",
        "description": "15 jours entre Cape Town et le désert du Namib : routes côtières, dunes rouges et lumière africaine.",
        "duration_days": 15, "duration_nights": 14, "base_price": 3900,
        "stops": [
            ("Cape Town", 1, 3, [
                ("The Silo", 5, "Cape Town", 320),
                ("Protea Fire & Ice", 4, "Cape Town", 180),
            ]),
            ("Cederberg", 4, 5, [
                ("Bushmans Kloof", 5, "Cederberg", 260),
            ]),
            ("Sossusvlei", 10, 12, [
                ("Little Kulala", 4, "Sossusvlei", 340),
            ]),
            ("Swakopmund", 13, 14, [
                ("The Stiltz", 4, "Swakopmund", 200),
            ]),
        ],
        "motorcycles": [
            ("BMW", "R1300GS", 2024, 1300, 140),
            ("Honda", "Africa Twin", 2023, 1084, 125),
        ],
        "activities": [
            ("Vol en montgolfière au-dessus des dunes", "Lever de soleil sur Sossusvlei depuis les airs.", False, 180),
            ("Kruger? Non - Cape Point", "Session photo au Cape of Good Hope.", True, 0),
        ],
        "dates": [("2026-10-05", 8), ("2026-11-02", 7), ("2027-03-08", 9), ("2027-04-12", 6)],
    },
    {
        "name": "Pyrenees Circuit",
        "slug": "pyrenees-circuit",
        "package_code": "PYR",
        "description": "8 jours de cols pyrénéens entre France et Espagne, de Biarritz à Carcassonne.",
        "duration_days": 8, "duration_nights": 7, "base_price": 1600,
        "stops": [
            ("Pau", 1, 2, [
                ("Hôtel Parc Beaumont", 4, "Pau", 130),
            ]),
            ("Lourdes", 3, 4, [
                ("Grand Hôtel Moderne", 3, "Lourdes", 95),
            ]),
            ("Luchon", 5, 6, [
                ("Hôtel Corneille", 3, "Luchon", 110),
            ]),
            ("Carcassonne", 7, 7, [
                ("Hôtel de la Cité", 4, "Carcassonne", 190),
            ]),
        ],
        "motorcycles": [
            ("Yamaha", "Tracer 9 GT", 2024, 890, 100),
            ("BMW", "R1250RT", 2023, 1254, 110),
        ],
        "activities": [
            ("Col du Tourmalet", "L'un des cols les plus célèbres du Tour de France.", True, 0),
            ("Dégustation de jambon de Bayonne", "Étape gourmande avec producteur local.", False, 35),
        ],
        "dates": [("2026-09-14", 8), ("2027-05-10", 9), ("2027-06-21", 7)],
    },
    {
        "name": "Scottish Highlands",
        "slug": "scottish-highlands",
        "package_code": "SCO",
        "description": "7 jours de routes escarpées, lochs et châteaux à travers les Highlands écossaises.",
        "duration_days": 7, "duration_nights": 6, "base_price": 1900,
        "stops": [
            ("Glasgow", 1, 1, [
                ("Blythswood Square", 5, "Glasgow", 230),
            ]),
            ("Fort William", 2, 3, [
                ("Nevis Bank Inn", 3, "Fort William", 140),
            ]),
            ("Inverness", 4, 5, [
                ("Hotel Heathmount", 4, "Inverness", 170),
            ]),
            ("Isle of Skye", 6, 6, [
                ("Skeabost House", 4, "Skye", 210),
            ]),
        ],
        "motorcycles": [
            ("Triumph", "Bonneville T120", 2023, 1200, 95),
            ("Harley-Davidson", "Pan America", 2024, 1252, 125),
        ],
        "activities": [
            ("Route du North Coast 500", "La plus belle route côtière d'Écosse.", True, 0),
            ("Distillerie de whisky", "Visite et dégustation dans une distillerie historique.", False, 50),
        ],
        "dates": [("2026-09-01", 8), ("2027-05-24", 8), ("2027-07-12", 9)],
    },
    {
        "name": "Tuscany & Umbria",
        "slug": "tuscany-umbria",
        "package_code": "TUS",
        "description": "6 jours de collines dorées, villages perchés et gastronomie italienne.",
        "duration_days": 6, "duration_nights": 5, "base_price": 1400,
        "stops": [
            ("Florence", 1, 2, [
                ("Hotel Bernini Palace", 5, "Florence", 240),
                ("Hotel Alessandra", 3, "Florence", 120),
            ]),
            ("Sienna", 3, 4, [
                ("Grand Hotel Continental", 5, "Sienna", 220),
            ]),
            ("Perugia", 5, 5, [
                ("Hotel Brufani", 4, "Perugia", 190),
            ]),
        ],
        "motorcycles": [
            ("Ducati", "Streetfighter V2", 2023, 955, 115),
            ("Moto Guzzi", "V7 Stone", 2024, 853, 85),
        ],
        "activities": [
            ("Dégustation de chianti", "Domaine viticole au cœur du Chianti.", False, 40),
            ("Truffes d'Ombrie", "Marché aux truffes de Norcia avec dégustation.", False, 55),
        ],
        "dates": [("2026-09-07", 8), ("2027-05-17", 8), ("2027-06-28", 6), ("2027-09-20", 7)],
    },
    {
        "name": "Corsica Explorer",
        "slug": "corsica-explorer",
        "package_code": "COR",
        "description": "9 jours sur l'île de beauté : routes côtières vertigineuses et montagnes sauvages.",
        "duration_days": 9, "duration_nights": 8, "base_price": 2400,
        "stops": [
            ("Ajaccio", 1, 2, [
                ("Hotel Les Mouettes", 4, "Ajaccio", 160),
            ]),
            ("Bonifacio", 3, 4, [
                ("Hotel Version Maquis", 4, "Bonifacio", 200),
            ]),
            ("Corte", 5, 6, [
                ("Hotel de la Restonica", 3, "Corte", 120),
            ]),
            ("Calvi", 7, 8, [
                ("Hotel La Villa", 4, "Calvi", 230),
            ]),
        ],
        "motorcycles": [
            ("KTM", "890 Adventure", 2024, 889, 105),
            ("BMW", "F900 GS", 2023, 895, 100),
        ],
        "activities": [
            ("Croisière vers les Lavezzi", "Bateau vers les îles granitiques au sud de Bonifacio.", False, 70),
            ("Sentier mare a mare", "Randonnée segment dans la montagne corse.", True, 0),
        ],
        "dates": [("2026-09-21", 8), ("2027-05-03", 8), ("2027-06-14", 9), ("2027-08-30", 7)],
    },
    {
        "name": "Atlas Morocco Rally",
        "slug": "atlas-morocco",
        "package_code": "ATL",
        "description": "12 jours de pistes et de villages berbères à travers le Grand Atlas et le désert.",
        "duration_days": 12, "duration_nights": 11, "base_price": 3200,
        "stops": [
            ("Marrakech", 1, 2, [
                ("El Fenn", 5, "Marrakech", 300),
            ]),
            ("Ouarzazate", 3, 5, [
                ("Hotel Le Riad Salam", 4, "Ouarzazate", 160),
            ]),
            ("Merzouga", 6, 8, [
                ("Kasbah du Touareg", 4, "Merzouga", 180),
            ]),
            ("Todra Gorge", 9, 10, [
                ("Hotel Xaluca Dades", 4, "Todra", 150),
            ]),
        ],
        "motorcycles": [
            ("KTM", "790 Adventure R", 2024, 799, 110),
            ("Yamaha", "Tenere 700", 2023, 689, 105),
        ],
        "activities": [
            ("Nuit en bivouac dans les dunes", "Campement berbère au cœur de l'erg Chebbi.", False, 80),
            ("Ferme d'huile d'argan", "Visite et atelier de production d'argan.", True, 0),
        ],
        "dates": [("2026-10-19", 8), ("2027-02-15", 10), ("2027-03-22", 9), ("2027-11-08", 7)],
    },
]

# Number of extra departure dates to add per program, in addition to the ones above.
# Must be >= 11 so every example month in month_spread_dates() gets covered.
EXTRA_DATES_PER_PROGRAM = 11


def month_spread_dates(program_dates, base_price, count):
    """Build plausible extra departure dates — one per example month.

    Guarantees every example month receives at least one extra departure date
    (unless the program already has a date in that month).  The *count*
    parameter is kept for backward compatibility but the loop always runs
    through every example month.

    Returns a list of (start_date_iso, available_spots).
    """
    months = [(2026, 9), (2026, 10), (2027, 3), (2027, 4), (2027, 5),
              (2027, 6), (2027, 7), (2027, 8), (2027, 9), (2027, 11), (2028, 2)]
    used = {d[0] for d in program_dates}
    out = []
    for y, m in months:
        start = date(y, m, 1)
        for day in (1, 8, 15, 22):
            d = start.replace(day=day)
            if d.isoformat() in used:
                continue
            out.append((d.isoformat(), random.randint(5, 12)))
            used.add(d.isoformat())
            break
    return out


def seed_options(cur):
    """Seed option catalogs (top cases, rear valises, helmets) plus insurance /
    passenger prices and motorcycle storage capacity for every program.

    Idempotent: sets pricing fields only when still 0, adds catalog rows only
    when a program has none yet. Default prices are plausible random-ish values
    the admin can edit later from the admin panel.
    """
    programs = cur.execute(
        "SELECT id, base_price, insurance_price, passenger_price FROM programs"
    ).fetchall()
    for prog in programs:
        pid, base = prog["id"], prog["base_price"]

        if (prog["insurance_price"] or 0) <= 0:
            cur.execute("UPDATE programs SET insurance_price = ? WHERE id = ?", (round(base * 0.05), pid))
        if (prog["passenger_price"] or 0) <= 0:
            cur.execute("UPDATE programs SET passenger_price = ? WHERE id = ?", (round(base * 0.025), pid))

        has_top = cur.execute("SELECT COUNT(*) AS n FROM top_cases WHERE program_id = ?", (pid,)).fetchone()["n"]
        if not has_top:
            for liters, mult in [(30, 0.012), (45, 0.016), (58, 0.02)]:
                cur.execute(
                    "INSERT INTO top_cases (program_id, liters, price, active) VALUES (?,?,?,1)",
                    (pid, liters, round(base * mult)),
                )

        has_valise = cur.execute("SELECT COUNT(*) AS n FROM valises WHERE program_id = ?", (pid,)).fetchone()["n"]
        if not has_valise:
            for liters, mult in [(35, 0.01), (42, 0.014)]:
                cur.execute(
                    "INSERT INTO valises (program_id, liters, price, active) VALUES (?,?,?,1)",
                    (pid, liters, round(base * mult)),
                )

        has_helmet = cur.execute("SELECT COUNT(*) AS n FROM helmets WHERE program_id = ?", (pid,)).fetchone()["n"]
        if not has_helmet:
            for size, mult in [("S", 0.005), ("M", 0.005), ("L", 0.005), ("XL", 0.006)]:
                cur.execute(
                    "INSERT INTO helmets (program_id, size, price, active) VALUES (?,?,?,1)",
                    (pid, size, round(base * mult)),
                )

        motos = cur.execute("SELECT id, storage_capacity FROM motorcycles WHERE program_id = ?", (pid,)).fetchall()
        for mo in motos:
            if (mo["storage_capacity"] or 0) <= 0:
                cap = 30 + (mo["id"] % 3) * 5
                cur.execute("UPDATE motorcycles SET storage_capacity = ? WHERE id = ?", (cap, mo["id"]))


def main():
    SQLiteDatabase.connect()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    for prog in PROGRAMS:
        existing = cur.execute("SELECT id FROM programs WHERE slug = ?", (prog["slug"],)).fetchone()
        if existing:
            print(f"skip (exists): {prog['slug']}")
            continue

        cur.execute(
            """INSERT INTO programs (name, slug, package_code, description, duration_days,
               duration_nights, base_price, insurance_price, passenger_price, active, created_at, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,1,datetime('now'),datetime('now'))""",
            (prog["name"], prog["slug"], prog["package_code"], prog["description"],
             prog["duration_days"], prog["duration_nights"], prog["base_price"],
             round(prog["base_price"] * 0.05), round(prog["base_price"] * 0.025)),
        )
        pid = cur.lastrowid

        # Stops + hotels
        for so, (loc, d_from, d_to, hotels) in enumerate(prog["stops"], start=1):
            cur.execute(
                "INSERT INTO stops (program_id, location, day_from, day_to, sort_order, created_at) VALUES (?,?,?,?,?,datetime('now'))",
                (pid, loc, d_from, d_to, so),
            )
            sid = cur.lastrowid
            for hname, stars, hloc, pn in hotels:
                cur.execute(
                    """INSERT INTO hotels (program_id, stop_id, name, stars, location,
                       price_per_night, available, created_at) VALUES (?,?,?,?,?,?,1,datetime('now'))""",
                    (pid, sid, hname, stars, hloc, pn),
                )

        # Motorcycles
        for idx, (brand, model, year, cc, ppd) in enumerate(prog["motorcycles"]):
            cur.execute(
                """INSERT INTO motorcycles (program_id, brand, model, year, cc, storage_capacity, price_per_day,
                   available, created_at) VALUES (?,?,?,?,?,?,?,1,datetime('now'))""",
                (pid, brand, model, year, cc, 30 + (idx % 3) * 5, ppd),
            )

        # Activities
        for an, ad, inc, ep in prog["activities"]:
            cur.execute(
                "INSERT INTO activities (program_id, name, description, included, extra_price, created_at) VALUES (?,?,?,?,?,datetime('now'))",
                (pid, an, ad, 1 if inc else 0, ep),
            )

        # Dates
        all_dates = prog["dates"] + month_spread_dates(prog["dates"], prog["base_price"], EXTRA_DATES_PER_PROGRAM)
        for start_iso, spots in all_dates:
            start = date.fromisoformat(start_iso)
            end = add_days(start, prog["duration_days"])
            cur.execute(
                """INSERT INTO dates (program_id, start_date, end_date, available_spots, price_override, active, created_at)
                   VALUES (?,?,?,?,NULL,1,datetime('now'))""",
                (pid, start.isoformat(), end.isoformat(), spots),
            )

        print(f"seeded: {prog['slug']} ({len(prog['stops'])} stops, "
              f"{len(prog['motorcycles'])} bikes, {len(prog['activities'])} activities, {len(all_dates)} dates)")

    seed_options(cur)

    conn.commit()

    # Summary
    print("\n--- Summary ---")
    for t in ["programs", "motorcycles", "hotels", "stops", "activities", "dates",
              "top_cases", "valises", "helmets"]:
        n = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        print(f"{t}: {n}")

    # Update the legacy 'Cairo' program's dates to be a bit richer? keep as-is.
    conn.close()
    print("\nDone.")


if __name__ == "__main__":
    main()
