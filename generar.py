"""Genera fnatic.ics con los próximos partidos de Fnatic en LoL y Valorant.

Fuentes:
  - LoL: Leaguepedia (lol.fandom.com, API Cargo, sin clave)
  - Valorant: vlrggapi.vercel.app (API comunitaria de vlr.gg, sin clave)

Si una fuente falla, se reutilizan los últimos partidos guardados de ese juego
(cache.json), para que un fallo puntual no vacíe el calendario.
"""
import json
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ICS = ROOT / "fnatic.ics"
CACHE = ROOT / "cache.json"
UA = {"User-Agent": "fnatic-calendario/1.0 (calendario personal)"}
NOW = datetime.now(timezone.utc)
KEEP_PAST = timedelta(days=30)  # partidos recientes que se mantienen en el calendario


def get_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def lol_matches():
    since = (NOW - KEEP_PAST).strftime("%Y-%m-%d %H:%M:%S")
    params = {
        "action": "cargoquery",
        "format": "json",
        "tables": "MatchSchedule",
        "fields": "Team1,Team2,DateTime_UTC,OverviewPage,BestOf",
        "where": f"(Team1='Fnatic' OR Team2='Fnatic') AND DateTime_UTC>'{since}'",
        "order_by": "DateTime_UTC",
        "limit": "100",
    }
    data = get_json("https://lol.fandom.com/api.php?" + urllib.parse.urlencode(params))
    rows = data["cargoquery"]
    out = []
    for row in rows:
        m = row["title"]
        opp = m["Team2"] if m["Team1"] == "Fnatic" else m["Team1"]
        if not opp or not m.get("DateTime UTC"):
            continue
        page = m.get("OverviewPage") or ""
        parts = page.split("/")
        event = parts[0] + (" " + parts[-1].replace(" Season", "") if len(parts) > 1 else "")
        out.append({
            "game": "LoL",
            "opp": opp,
            "start": m["DateTime UTC"].replace(" ", "T") + "Z",
            "event": event,
            "bo": m.get("BestOf") or "",
            "url": "https://lol.fandom.com/wiki/" + urllib.parse.quote(page.replace(" ", "_"), safe="/"),
        })
    return out


def val_matches():
    data = get_json("https://vlrggapi.vercel.app/match?q=upcoming")
    segs = data["data"]["segments"]
    is_fnc = lambda s: (s or "").strip().lower() == "fnatic"
    out = []
    for s in segs:
        if not (is_fnc(s.get("team1")) or is_fnc(s.get("team2"))):
            continue
        opp = s["team2"] if is_fnc(s.get("team1")) else s["team1"]
        out.append({
            "game": "VAL",
            "opp": opp,
            "start": s["unix_timestamp"].replace(" ", "T") + "Z",
            "event": s.get("match_event") or "Valorant",
            "bo": "",
            "url": s.get("match_page") or "https://www.vlr.gg/team/2593/fnatic",
        })
    return out


def esc(text):
    return re.sub(r"([,;\\])", r"\\\1", text).replace("\n", "\\n")


def uid(m):
    key = re.sub(r"[^a-z0-9]", "", m["opp"].lower())
    return f"fnatic-{m['game'].lower()}-{m['start'][:16].replace(':', '').replace('-', '')}-{key}@fnatic-calendario"


def build_ics(matches):
    stamp = NOW.strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//fnatic-calendario//ES", "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH", "X-WR-CALNAME:Fnatic", "X-WR-CALDESC:Partidos de Fnatic en LoL y Valorant",
        "REFRESH-INTERVAL;VALUE=DURATION:PT6H", "X-PUBLISHED-TTL:PT6H",
    ]
    for m in matches:
        start = datetime.strptime(m["start"], "%Y-%m-%dT%H:%M:%SZ")
        end = start + timedelta(hours=3 if m["game"] == "VAL" else 2)
        desc = " · ".join(x for x in [m["event"], ("BO" + m["bo"]) if m["bo"] else ""] if x)
        lines += [
            "BEGIN:VEVENT",
            f"UID:{uid(m)}",
            f"DTSTAMP:{stamp}",
            f"DTSTART:{start.strftime('%Y%m%dT%H%M%SZ')}",
            f"DTEND:{end.strftime('%Y%m%dT%H%M%SZ')}",
            f"SUMMARY:{esc('Fnatic vs ' + m['opp'] + ' (' + m['game'] + ')')}",
            f"DESCRIPTION:{esc(desc)}",
            f"URL:{m['url']}",
            "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{esc('Fnatic vs ' + m['opp'])}",
            "TRIGGER:-PT30M", "END:VALARM",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def main():
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    matches, failures = [], []
    for game, fetch in (("LoL", lol_matches), ("VAL", val_matches)):
        try:
            got = fetch()
            cache[game] = got
        except Exception as e:  # noqa: BLE001 - se informa y se usa la caché
            failures.append(f"{game}: {e}")
            got = cache.get(game, [])
        matches += got
    cutoff = NOW - KEEP_PAST
    matches = [m for m in matches if datetime.strptime(m["start"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) > cutoff]
    matches.sort(key=lambda m: m["start"])
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1) + "\n")
    ICS.write_text(build_ics(matches), newline="")
    print(f"{len(matches)} partidos escritos en {ICS.name}")
    for f in failures:
        print("Aviso, fuente fallida (se usó la caché):", f, file=sys.stderr)
    if len(failures) == 2 and not matches:
        sys.exit(1)


if __name__ == "__main__":
    main()
