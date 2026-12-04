#!/usr/bin/env python3
"""Today's and tomorrow's schedule (Central time) from ESPN's free scoreboard, for every
sport the app shows, so "Your Teams Today" never depends on whether a picks run has built
that sport's slate yet. Writes a small JSON file: {"at": ISO, "g": [rows]}.
Usage: python3 -I tools/my_games.py out.json
Added Dec 3 2026 (Scott OK'd it after the Stars game was missing until 4 PM)."""
import json, re, sys, datetime, urllib.request
from zoneinfo import ZoneInfo
CT = ZoneInfo("America/Chicago")
B = "https://site.api.espn.com/apis/site/v2/sports/"
LEAGUES = [("nfl", "football/nfl", ""), ("cfb", "football/college-football", "groups=80&limit=300"),
           ("nba", "basketball/nba", ""), ("nhl", "hockey/nhl", ""),
           ("cbb", "basketball/mens-college-basketball", "groups=50&limit=400"), ("mlb", "baseball/mlb", ""),
           ("soc", "soccer/eng.1", ""), ("soc", "soccer/esp.1", ""), ("soc", "soccer/ger.1", ""),
           ("soc", "soccer/ita.1", ""), ("soc", "soccer/fra.1", ""), ("soc", "soccer/usa.1", ""),
           ("soc", "soccer/uefa.champions", "")]

def get(url):
    for _ in range(3):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.load(r)
        except Exception:
            pass
    return None

def team(c):
    t = c.get("team", {})
    return {"abbr": t.get("abbreviation", ""), "name": t.get("displayName", ""), "short": t.get("shortDisplayName", ""),
            "team": "#" + (t.get("color") or "133A66"), "ink": "#FFFFFF",
            "rec": next((r.get("summary") for r in (c.get("records") or []) if r.get("type") in ("total", None) or r.get("name") == "overall"), ""),
            "rank": str((c.get("curatedRank") or {}).get("current") or "") if (c.get("curatedRank") or {}).get("current", 99) <= 25 else ""}

# Big-event label (Scott, Nov 19 idea; built Fri Dec 4 2026): ESPN notes a postseason or title game
# ("SEC Championship", "Rose Bowl", "AFC Wild Card Playoffs"). b=2 is the stronger look for title games.
KEY = re.compile(r"championship|bowl|playoff|final|world series|stanley cup|super bowl|tournament", re.I)
TOP = re.compile(r"championship|super bowl|world series|stanley cup final|nba finals|final four|title game|\bcup final\b", re.I)
CONF = re.compile(r"(Big 12|Big Ten|SEC|ACC|Pac-12|MAC|Sun Belt|Mountain West|American|Conference USA|Big East|Big Sky|SWAC|MEAC|Ivy League|CAA|MVFC) Championship")

def big_event(e, c):
    notes = [str(n.get("headline") or "").strip() for n in (c.get("notes") or [])]
    h = next((n for n in notes if n), "")
    post = (e.get("season") or {}).get("type") == 3
    if not h or not (post or KEY.search(h)):
        return None
    h = re.sub(r"\s+presented by .*$", "", h, flags=re.I)
    m = CONF.search(h)
    if m:
        h = m.group(0)
    h = re.sub(r"\s+", " ", h).strip()[:40]
    # where it is played, like TV shows it (Scott, Fri Dec 4 4:13 PM: city goes in the label)
    ad = ((c.get("venue") or {}).get("address") or {})
    city = ", ".join(x for x in (ad.get("city"), ad.get("state") or ad.get("country")) if x)
    return {"t": h, "c": city, "b": 2 if TOP.search(h) and " - " not in h else 1}  # "Big 5 Classic - Championship" stays the lighter look

def main(out):
    now = datetime.datetime.now(CT)
    days = [now.date(), now.date() + datetime.timedelta(days=1)]
    rows, fails = [], []
    for sp, path, q in LEAGUES:
        for d in days:
            url = B + path + "/scoreboard?" + (q + "&" if q else "") + "dates=" + d.strftime("%Y%m%d")
            j = get(url)
            if j is None:
                fails.append(path); continue
            for e in j.get("events", []):
                c = (e.get("competitions") or [{}])[0]
                cs = {x.get("homeAway"): x for x in c.get("competitors", [])}
                if "home" not in cs or "away" not in cs:
                    continue
                st = (c.get("status") or {}).get("type", {}).get("state", "")
                if st == "post":
                    continue
                ev = big_event(e, c)
                bc = c.get("broadcasts") or []
                tv = ", ".join(n for b in bc for n in (b.get("names") or []))[:30]
                row = {"sp": sp, "id": e.get("id"), "start": e.get("date"), "away": team(cs["away"]),
                       "home": team(cs["home"]), "tv": tv}
                # market line from ESPN (DraftKings), so the app can show each team's chance to win
                det = str(((c.get("odds") or [{}])[0] or {}).get("details") or "").strip()
                parts = det.rsplit(" ", 1)
                if len(parts) == 2 and parts[1].lstrip("+-").replace(".", "", 1).isdigit():
                    ab, num = parts
                    side = "a" if ab == row["away"]["abbr"] else "h" if ab == row["home"]["abbr"] else ""
                    if side:
                        row["line"] = {"side": side, "txt": num, "src": "DraftKings via ESPN"}
                if ev:
                    row["ev"] = ev
                rows.append(row)
    seen, uniq = set(), []
    for r in rows:
        if r["id"] in seen:
            continue
        seen.add(r["id"]); uniq.append(r)
    json.dump({"at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "g": uniq},
              open(out, "w"), separators=(",", ":"))
    print(f"{len(uniq)} games, {len(set(fails))} leagues failed{': ' + ', '.join(sorted(set(fails))) if fails else ''}")

if __name__ == "__main__":
    main(sys.argv[1])
