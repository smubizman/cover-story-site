#!/usr/bin/env python3
"""Today's and tomorrow's schedule (Central time) from ESPN's free scoreboard, for every
sport the app shows, so "Your Teams Today" never depends on whether a picks run has built
that sport's slate yet. Writes a small JSON file: {"at": ISO, "g": [rows]}.
Usage: python3 -I tools/my_games.py out.json
Added Dec 3 2026 (Scott OK'd it after the Stars game was missing until 4 PM)."""
import json, os, re, sys, datetime, urllib.request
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

# Pick'em "This Week's 10" (Scott, Fri Dec 4 2026 5:33 PM): the 10 biggest games Mon-Sun, at most 3 per sport,
# chosen once (the first run of the week) and then kept: later runs reuse the list saved in the site's data.json.
SPW = {"nfl": 7, "cfb": 5, "nba": 3, "cbb": 2, "nhl": 2, "soc": 1.5, "mlb": 1}
NAT = re.compile(r"^(ABC|CBS|NBC|FOX|ESPN|ESPN2|ESPNU|FS1|TNT|TBS|truTV|CBSSN|BTN|SECN|SEC Network|ACCN|ACC Network|NFL Network|NBA TV|Prime Video|Peacock|Netflix)$", re.I)
BIG = re.compile(r"^(ABC|CBS|NBC|FOX|ESPN|TNT|TBS|Prime Video|Amazon|Netflix|Peacock)$", re.I)

def week_ten(now):
    mon = now.date() - datetime.timedelta(days=now.weekday())
    here = os.path.dirname(os.path.abspath(__file__))
    try:  # keep the list once it is made for this week
        old = json.load(open(os.path.join(here, "..", "data.json")))["dash"]["myGames"].get("wk")
        if old and old.get("start") == mon.isoformat() and len(old.get("g") or []) >= 5:
            return old
    except Exception:
        pass
    favs = []
    try:
        favs = [(f.get("sp"), f.get("abbr")) for f in json.load(open(os.path.join(here, "..", "data.json")))["ui"]["favs"]["teams"]]
    except Exception:
        pass
    cand = []
    for sp, path, q in LEAGUES:
        for i in range(7):
            d = mon + datetime.timedelta(days=i)
            j = get(B + path + "/scoreboard?" + (q + "&" if q else "") + "dates=" + d.strftime("%Y%m%d"))
            for e in (j or {}).get("events", []):
                c = (e.get("competitions") or [{}])[0]
                cs = {x.get("homeAway"): x for x in c.get("competitors", [])}
                if "home" not in cs or "away" not in cs:
                    continue
                tvs = [n.strip() for b in (c.get("broadcasts") or []) for n in (b.get("names") or [])]
                start = e.get("date") or ""
                try:
                    hr = datetime.datetime.fromisoformat(start.replace("Z", "+00:00")).astimezone(CT).hour
                except Exception:
                    hr = 12
                a, h = team(cs["away"]), team(cs["home"])
                sc = SPW.get(sp, 1)
                if any(NAT.match(t) for t in tvs): sc += 6
                if any(BIG.match(t) for t in tvs): sc += 2
                if hr >= 19 or hr < 3: sc += 2
                if sp == "nfl" and 15 <= hr < 17: sc += 1
                if a["rank"] or h["rank"]: sc += 1.5
                if a["rank"] and h["rank"]: sc += 1.5
                ev = big_event(e, c)
                if ev: sc += 6 if ev["b"] == 2 else 3
                if (sp, a["abbr"]) in favs or (sp, h["abbr"]) in favs: sc += 5
                cand.append({"sp": sp, "a": a["abbr"], "h": h["abbr"], "an": a["short"] or a["name"], "hn": h["short"] or h["name"],
                             "start": start, "tv": ", ".join(tvs)[:30], "s": round(sc, 1), "id": e.get("id")})
    seen, pick, per = set(), [], {}
    for x in sorted(cand, key=lambda x: (-x["s"], x["start"])):
        if x["id"] in seen or per.get(x["sp"], 0) >= 3:
            continue
        seen.add(x["id"]); pick.append(x); per[x["sp"]] = per.get(x["sp"], 0) + 1
        if len(pick) == 10:
            break
    pick.sort(key=lambda x: x["start"])
    if pick:
        top = max(pick, key=lambda x: x["s"]); top["gow"] = 1  # Game of the Week counts double
    return {"start": mon.isoformat(), "g": pick}


# Golf in the Games row (Scott, Sat Dec 5 2026 6:50 AM): the PGA event in progress or starting today, with round, TV and the top 5.
def golf_now(now):
    d = get(B + "golf/pga/scoreboard")
    if not d:
        return None
    for e in d.get("events", []):
        st = (e.get("status") or {}).get("type") or {}
        try:
            s0 = datetime.datetime.fromisoformat(e.get("date", "").replace("Z", "+00:00"))
            s1 = datetime.datetime.fromisoformat((e.get("endDate") or e.get("date", "")).replace("Z", "+00:00"))
        except Exception:
            continue
        if not (s0 - datetime.timedelta(hours=30) <= now <= s1 + datetime.timedelta(hours=30)) or st.get("completed"):
            continue
        c = (e.get("competitions") or [{}])[0]
        tv = ", ".join(n for b in (c.get("broadcasts") or []) for n in (b.get("names") or []))[:30]
        top = []
        comp = c.get("competitors") or []
        holes = [[len(l.get("linescores") or []) for l in (p.get("linescores") or [])] for p in comp[:20]]
        done_r = max((sum(1 for h in hs if h >= 18) for hs in holes), default=0)
        live_r = any(len(hs) > done_r and hs[done_r] > 0 for hs in holes)
        label = ("Round %d · live" % (done_r + 1)) if live_r else (("Round %d today" % (done_r + 1)) if done_r < 4 and done_r > 0 else ("Round 1 today" if done_r == 0 else "Final round done"))
        for p in comp[:5]:
            ls = p.get("linescores") or []
            thru = next((len(l.get("linescores") or []) for l in reversed(ls) if l.get("linescores")), 0)
            top.append({"n": (p.get("athlete") or {}).get("displayName", ""), "sc": str(p.get("score") or "E"), "pos": p.get("order") or len(top) + 1})
        return {"name": e.get("name", ""), "short": e.get("shortName", ""), "id": e.get("id"), "start": e.get("date"), "end": e.get("endDate"),
                "round": (c.get("status") or {}).get("period") or 1, "label": label, "state": st.get("state", ""), "detail": st.get("shortDetail") or st.get("detail") or "",
                "tv": tv, "top": top}
    return None

# Your teams' next games (Scott, Sat Dec 5 2026 6:49 AM): the next game within 21 days for each team in ui.favs, from ESPN team schedules.
SPATH = {"nfl": "football/nfl", "cfb": "football/college-football", "nba": "basketball/nba", "nhl": "hockey/nhl",
         "cbb": "basketball/mens-college-basketball", "mlb": "baseball/mlb"}
TINFO = {}
def tinfo(sp, abbr, tid=None):
    k = sp + ":" + abbr
    if k not in TINFO:
        # ESPN's team id works for every team; the abbreviation fails for some (UTSA, Sun Dec 6 2026: no record on the card)
        d = (get(B + SPATH[sp] + "/teams/" + str(tid)) if tid else None) or get(B + SPATH[sp] + "/teams/" + abbr.lower()) or {}
        t = d.get("team") or {}
        items = ((t.get("record") or {}).get("items") or [])
        TINFO[k] = {"color": t.get("color"), "rec": (items[0].get("summary") if items else "")}
    return TINFO[k]

def next_games(now):
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        favs = ((json.load(open(os.path.join(here, "..", "data.json"))).get("ui") or {}).get("favs") or {}).get("teams") or []
    except Exception:
        favs = []
    out = []
    for t in favs:
        sp, ab = t.get("sp"), str(t.get("abbr") or "")
        if sp not in SPATH or not ab:
            continue
        d = get(B + SPATH[sp] + "/teams/" + ab.lower() + "/schedule")
        if not d:
            continue
        for e in d.get("events", []):
            try:
                t0 = datetime.datetime.fromisoformat(e.get("date", "").replace("Z", "+00:00"))
            except Exception:
                continue
            if t0 < now - datetime.timedelta(hours=4) or t0 > now + datetime.timedelta(days=21):
                continue
            c = (e.get("competitions") or [{}])[0]
            st = ((c.get("status") or {}).get("type") or {}).get("state", "")
            if st == "post":
                continue
            cs = {x.get("homeAway"): x for x in c.get("competitors", [])}
            if "home" not in cs or "away" not in cs:
                continue
            bc = c.get("broadcasts") or []
            tv = ", ".join((b.get("media") or {}).get("shortName") or "" for b in bc if (b.get("media") or {}).get("shortName"))[:30]
            A, Hm = team(cs["away"]), team(cs["home"])
            for T, X in ((A, cs["away"]), (Hm, cs["home"])):  # record and color for both teams (Scott, Sat Dec 5 7:24 AM: the next-game cards looked empty)
                info = tinfo(sp, T["abbr"], (X.get("team") or {}).get("id"))
                if info.get("color"):
                    T["team"] = "#" + info["color"]
                if info.get("rec"):
                    T["rec"] = info["rec"]
            out.append({"sp": sp, "fav": ab, "id": e.get("id"), "start": e.get("date"), "away": A, "home": Hm,
                        "tv": tv, "n": 1 if c.get("neutralSite") else 0, "standing": (d.get("team") or {}).get("standingSummary") or "",
                        "venue": ((c.get("venue") or {}).get("fullName") or "")})
            break
    return out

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
                if c.get("neutralSite"):  # Scott, Sat Dec 5: neutral-site games say "vs", not "at"
                    row["n"] = 1
                rows.append(row)
    seen, uniq = set(), []
    for r in rows:
        if r["id"] in seen:
            continue
        seen.add(r["id"]); uniq.append(r)
    try:
        wk = week_ten(now)
    except Exception as e:  # the week list is extra; never let it break the schedule
        print("week list skipped:", e); wk = None
    extra = {}
    try:
        gf = golf_now(datetime.datetime.now(datetime.timezone.utc))
        if gf:
            extra["golf"] = gf
    except Exception as e:
        print("golf skipped:", e)
    try:
        nx = next_games(datetime.datetime.now(datetime.timezone.utc))
        if nx:
            extra["nx"] = nx
    except Exception as e:
        print("next games skipped:", e)
    json.dump({"at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "g": uniq, **({"wk": wk} if wk else {}), **extra},
              open(out, "w"), separators=(",", ":"))
    print(f"{len(uniq)} games, {len(set(fails))} leagues failed{': ' + ', '.join(sorted(set(fails))) if fails else ''}")

if __name__ == "__main__":
    main(sys.argv[1])
