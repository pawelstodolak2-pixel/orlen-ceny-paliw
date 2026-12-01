from __future__ import annotations

import json
import os
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from scrape_orlen import update_csv

WARSAW = ZoneInfo("Europe/Warsaw")
DATA_DIR = Path("data")
CSV_PATH = DATA_DIR / "orlen_prices.csv"
JSON_PATH = DATA_DIR / "prices.json"

# Przybliżone gęstości w kg/m³ w temperaturze referencyjnej 15°C.
# To wartości orientacyjne, a nie parametry gwarantowane przez ORLEN.
# Zmień je, jeśli masz dokładne dane dla konkretnego produktu.
DENSITIES_KG_M3 = {
    "eurosuper 95": 745,
    "super plus 98": 750,
    "ekodiesel": 835,
    "arktyczny 2": 835,
    "miejski super": 835,
    "ekoterm": 845,
}

def density_for(name: str):
    normalized = name.casefold()
    for product, density in DENSITIES_KG_M3.items():
        if product in normalized:
            return density
    return None

def main() -> None:
    now = datetime.now(WARSAW)

    # GitHub ma dwa wpisy cron (czas zimowy i letni).
    # Wykonujemy automatyczne pobranie tylko wtedy, gdy w Polsce jest po północy.
    # Uruchomienie ręczne z Actions zawsze działa.
    if os.getenv("GITHUB_EVENT_NAME") == "schedule" and now.hour != 0:
        print(f"Pominięto: w Polsce jest {now:%H:%M}, nie północ.")
        return

    DATA_DIR.mkdir(exist_ok=True)
    print("Pobieranie archiwum cen ORLEN...")

    rows = update_csv(CSV_PATH, year=now.year)

    normalized_rows = []
    for row in rows:
        try:
            value = float(str(row.get("value", "")).replace(",", "."))
        except (TypeError, ValueError):
            continue

        name = row.get("product_name_pl") or row.get("product_symbol") or "Nieznane paliwo"
        unit = row.get("unit") or ""
        density = density_for(name)

        # API może zwracać ceny w PLN/m³ albo bezpośrednio w PLN/t.
        unit_lower = unit.casefold().replace(" ", "")
        if "/t" in unit_lower or "pln/t" in unit_lower or "zł/t" in unit_lower:
            price_per_tonne = value
            density_used = None
            conversion_note = "wartość źródłowa w PLN/t"
        elif density and ("/m3" in unit_lower or "m³" in unit_lower or "m3" in unit_lower):
            price_per_tonne = value / (density / 1000)
            density_used = density
            conversion_note = "szacunek na podstawie orientacyjnej gęstości"
        else:
            price_per_tonne = None
            density_used = None
            conversion_note = "brak danych do wiarygodnego przeliczenia na tonę"

        normalized_rows.append({
            "category": row.get("category", ""),
            "product_id": row.get("product_id", ""),
            "symbol": row.get("product_symbol", ""),
            "name": name,
            "date": row.get("effective_date", ""),
            "publish_from": row.get("publish_from", ""),
            "location": row.get("location_name", ""),
            "location_symbol": row.get("location_symbol", ""),
            "source_price": value,
            "source_unit": unit,
            "price_per_tonne": round(price_per_tonne, 2) if price_per_tonne is not None else None,
            "density_kg_m3": density_used,
            "conversion_note": conversion_note,
            "source_url": row.get("source_url", "https://www.orlen.pl/pl/dla-biznesu/hurtowe-ceny-paliw"),
        })

    # Zmiana jest liczona względem poprzedniej ceny tego samego produktu
    # i lokalizacji (np. regionu LPG), według daty obowiązywania.
    normalized_rows.sort(
        key=lambda item: (
            item["category"], item["symbol"], item["location_symbol"], item["date"]
        )
    )

    previous = {}
    for item in normalized_rows:
        key = (item["category"], item["symbol"], item["location_symbol"])
        current_price = item["price_per_tonne"]
        old_price = previous.get(key)

        if current_price is None or old_price is None:
            item["change_per_tonne"] = None
        else:
            item["change_per_tonne"] = round(current_price - old_price, 2)

        if current_price is not None:
            previous[key] = current_price

    # Najnowsze daty na górze w pliku JSON.
    normalized_rows.sort(
        key=lambda item: (item["date"], item["name"], item["location"]),
        reverse=True
    )

    payload = {
        "updated_at": now.isoformat(),
        "timezone": "Europe/Warsaw",
        "source": "ORLEN – hurtowe ceny paliw",
        "source_url": "https://www.orlen.pl/pl/dla-biznesu/hurtowe-ceny-paliw",
        "note": (
            "ORLEN publikuje ceny w jednostce źródłowej. Przeliczenia PLN/t "
            "dla produktów z ceną PLN/m³ są szacunkowe i używają orientacyjnej "
            "gęstości zapisanej w update_prices.py. Dla produktów bez znanej "
            "gęstości cena za tonę pozostaje pusta."
        ),
        "rows": normalized_rows,
    }

    JSON_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"Zapisano {len(normalized_rows)} rekordów.")
    print(f"Plik danych: {JSON_PATH}")

if __name__ == "__main__":
    main()
