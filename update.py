#!/usr/bin/env python3
"""Genera _site/data.json con calendario, meteo e scrittura del giorno.
Ogni sorgente e' indipendente: se una fallisce, le altre funzionano e l'errore
viene scritto nel campo "errors" e mostrato in basso nella pagina."""
import datetime as dt
import json
import os
import re
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup

TZ = ZoneInfo("Europe/Rome")
LAT, LON = 41.5006, 14.0719          # Colli a Volturno
DAYS = 4                              # oggi + 3 giorni
HIDE_LOCATION = os.environ.get("HIDE_LOCATION", "1") == "1"
UA = {"User-Agent": "Mozilla/5.0 (dashboard personale)"}
GIORNI = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio",
        "agosto", "settembre", "ottobre", "novembre", "dicembre"]


def now():
    return dt.datetime.now(TZ)


def get_verse():
    today = now()
    # 1) file locali con i passi biblici (verses_2026.json, verses_2027.json, ...)
    try:
        local = {}
        folder = os.path.dirname(os.path.abspath(__file__))
        for name in sorted(os.listdir(folder)):
            if name.startswith("verses_") and name.endswith(".json"):
                with open(os.path.join(folder, name), encoding="utf-8") as f:
                    local.update(json.load(f))
        key = today.date().isoformat()
        if key in local:
            return {"date": key, "text": local[key]}
    except Exception as exc:  # noqa: BLE001
        print(f"file locale dei passi non usato: {exc}")
    # 2) altrimenti (es. dal 2028) la scarica da wol.jw.org
    url = f"https://wol.jw.org/it/wol/h/r6/lp-i/{today.year}/{today.month}/{today.day}"
    r = requests.get(url, headers=UA, timeout=30)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    label = f"{GIORNI[today.weekday()]} {today.day} {MESI[today.month - 1]}"
    node = None
    for h in soup.find_all(["h1", "h2", "h3"]):
        if re.sub(r"\s+", " ", h.get_text()).strip().lower() == label:
            node = h.find_next("p", class_="themeScrp")
            break
    if node is None:  # la pagina mostra ieri / oggi / domani: oggi e' il secondo
        found = soup.find_all("p", class_="themeScrp")
        if found:
            node = found[1] if len(found) >= 3 else found[0]
    if node is None:
        raise RuntimeError("scrittura del giorno non trovata nella pagina")
    text = re.sub(r"\s+", " ", node.get_text()).strip()
    text = text.replace("( ", "(").replace(" )", ")")
    return {"date": today.date().isoformat(), "text": text}


def get_weather():
    r = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": LAT, "longitude": LON, "timezone": "Europe/Rome",
            "forecast_days": DAYS,
            "current": "temperature_2m,weather_code",
            "hourly": "temperature_2m,precipitation_probability,weather_code",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        },
        timeout=30,
    )
    r.raise_for_status()
    j = r.json()
    d, h = j["daily"], j["hourly"]
    return {
        "current": {"temp": j["current"]["temperature_2m"], "code": j["current"]["weather_code"]},
        "daily": [
            {"key": d["time"][i], "max": d["temperature_2m_max"][i], "min": d["temperature_2m_min"][i],
             "pp": d["precipitation_probability_max"][i], "code": d["weather_code"][i]}
            for i in range(len(d["time"]))
        ],
        "hourly": [
            {"t": h["time"][i], "temp": h["temperature_2m"][i],
             "pp": h["precipitation_probability"][i], "code": h["weather_code"][i]}
            for i in range(len(h["time"]))
        ],
    }


def get_events():
    url = os.environ.get("ICAL_URL", "").strip()
    if not url:
        raise RuntimeError("segreto ICAL_URL non impostato")
    import icalendar
    import recurring_ical_events

    resp = requests.get(url, headers=UA, timeout=30)
    resp.raise_for_status()
    cal = icalendar.Calendar.from_ical(resp.content)
    start = now().replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + dt.timedelta(days=DAYS)
    out = []
    for ev in recurring_ical_events.of(cal).between(start, end):
        s = ev.decoded("DTSTART")
        e = ev.decoded("DTEND") if "DTEND" in ev else s
        title = str(ev.get("SUMMARY", "(senza titolo)")).strip()
        loc = "" if HIDE_LOCATION else re.sub(r"\s*\n\s*", ", ", str(ev.get("LOCATION", ""))).strip()
        if isinstance(s, dt.datetime):
            s = s.astimezone(TZ) if s.tzinfo else s.replace(tzinfo=TZ)
            e = e.astimezone(TZ) if isinstance(e, dt.datetime) and e.tzinfo else (
                e.replace(tzinfo=TZ) if isinstance(e, dt.datetime) else s)
            out.append({"key": s.date().isoformat(), "s": s.strftime("%H:%M"),
                        "e": e.strftime("%H:%M") if e.date() == s.date() else "23:59",
                        "t": title, "l": loc, "all": False})
        else:  # evento di tutto il giorno
            day = s
            last = e if isinstance(e, dt.date) and e > s else s + dt.timedelta(days=1)
            while day < last:
                out.append({"key": day.isoformat(), "s": "00:00", "e": "23:59",
                            "t": title, "l": loc, "all": True})
                day += dt.timedelta(days=1)
    out.sort(key=lambda x: (x["key"], not x["all"], x["s"]))
    return out


def main():
    data = {"updated": dt.datetime.now(dt.timezone.utc).isoformat(), "errors": []}
    for name, fn in (("verse", get_verse), ("weather", get_weather), ("events", get_events)):
        try:
            data[name] = fn()
        except Exception as exc:  # noqa: BLE001
            data[name] = None
            data["errors"].append(f"{name}: {exc}")
            print(f"ERRORE {name}: {exc}")
    os.makedirs("_site", exist_ok=True)
    with open("_site/data.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    print("data.json scritto")


if __name__ == "__main__":
    main()
