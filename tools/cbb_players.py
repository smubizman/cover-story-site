#!/usr/bin/env python3
"""College basketball player values from ESPN's free box scores (Cover Story, rule A205, testing only).

Replaces Torvik's player stats (blocked by a bot check since Dec 7 2026) for pricing absences.
  python3 -I tools/cbb_players.py update            # fetch finished days not yet in the file
  python3 -I tools/cbb_players.py value TEAM "Name" ...   # points a team loses without these players
  python3 -I tools/cbb_players.py top TEAM          # the team's most valuable players
Value = (shrunk game score per 40 - bench level) x minutes per game / 40 x K. Game score is Hollinger's.
K and the bench level are first guesses; the Tuesday review checks them against the Pinnacle close.
"""
import json, os, sys, datetime as dt, urllib.request, concurrent.futures as cf

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "cbb_players.json")
START = dt.date(2026, 11, 2)
BENCH, PRIOR_MIN, K = 8.0, 120.0, 0.6
SB = "https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/scoreboard?groups=50&limit=400&dates=%s"
SUM = "https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/summary?event=%s"


def get(u):
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=25) as r:
                return json.load(r)
        except Exception:
            pass
    return None


def load():
    try:
        return json.load(open(OUT))
    except Exception:
        return {"days": [], "games": [], "teams": {}}


def num(x):
    try:
        return float(x)
    except Exception:
        return 0.0


def game_rows(ev):
    d = get(SUM % ev)
    if not d:
        return None
    out = []
    for tm in (d.get("boxscore") or {}).get("players") or []:
        ab = (tm.get("team") or {}).get("abbreviation")
        nm = (tm.get("team") or {}).get("displayName")
        st = (tm.get("statistics") or [{}])[0]
        keys = [k.upper() for k in (st.get("labels") or st.get("names") or [])]
        rows = []
        for a in st.get("athletes") or []:
            s = a.get("stats") or []
            if not s or a.get("didNotPlay"):
                continue
            v = dict(zip(keys, s))
            mn = num(v.get("MIN"))
            if mn <= 0:
                continue
            fg = str(v.get("FG", "0-0")).split("-"); ft = str(v.get("FT", "0-0")).split("-")
            fgm, fga = num(fg[0]), num(fg[-1]); ftm, fta = num(ft[0]), num(ft[-1])
            gs = (num(v.get("PTS")) + 0.4 * fgm - 0.7 * fga - 0.4 * (fta - ftm) + 0.7 * num(v.get("OREB")) + 0.3 * num(v.get("DREB"))
                  + num(v.get("STL")) + 0.7 * num(v.get("AST")) + 0.7 * num(v.get("BLK")) - 0.4 * num(v.get("PF")) - num(v.get("TO")))
            rows.append([(a.get("athlete") or {}).get("displayName", "?"), round(mn, 1), round(gs, 1)])
        if ab and rows:
            out.append([ab, nm, rows])
    return out


def update():
    D = load()
    done = set(D["days"]); seen = set(D["games"])
    today = (dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(hours=6)).date()
    days = [START + dt.timedelta(days=i) for i in range((today - START).days)]
    days = [d.strftime("%Y%m%d") for d in days if d.strftime("%Y%m%d") not in done]
    evs = []
    for ds in days:
        sb = get(SB % ds)
        if sb is None:
            continue
        ok = True
        for e in sb.get("events") or []:
            stt = ((e.get("status") or {}).get("type") or {})
            if stt.get("state") != "post":
                if stt.get("state") == "in":
                    ok = False
                continue
            if e["id"] not in seen:
                evs.append(e["id"])
        if ok:
            D["days"].append(ds)
    new = 0
    with cf.ThreadPoolExecutor(8) as ex:
        for ev, res in zip(evs, ex.map(game_rows, evs)):
            if not res:
                continue
            for ab, nm, rows in res:
                T = D["teams"].setdefault(ab, {"n": nm, "g": 0, "p": {}})
                T["g"] += 1
                for name, mn, gs in rows:
                    P = T["p"].setdefault(name, [0, 0.0, 0.0])
                    P[0] += 1; P[1] = round(P[1] + mn, 1); P[2] = round(P[2] + gs, 1)
            D["games"].append(ev); new += 1
    D["days"].sort(); D["at"] = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%dT%H:%MZ")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(D, open(OUT, "w"), separators=(",", ":"))
    print("cbbPlayers: +%d games, %d days, %d teams, %d games total" % (new, len(days), len(D["teams"]), len(D["games"])))


def pval(T, name):
    g, mn, gs = T["p"][name]
    per40 = (gs + BENCH * PRIOR_MIN / 40) / (mn + PRIOR_MIN) * 40
    mpg = mn / max(1, T["g"])
    return round((per40 - BENCH) * mpg / 40 * K, 2), round(mpg, 1), round(per40, 1)


def find(T, name):
    q = name.lower().replace(".", "").strip()
    names = list(T["p"])
    for n in names:
        if n.lower().replace(".", "") == q:
            return n
    last = q.split()[-1] if q else ""
    hits = [n for n in names if n.lower().replace(".", "").split()[-1:] == [last]]
    return hits[0] if len(hits) == 1 else None


def value(team, names):
    D = load(); T = D["teams"].get(team.upper())
    if not T:
        print("cbbOut: %s not found" % team); return
    tot, parts = 0.0, []
    for nm in names:
        n = find(T, nm)
        if not n:
            parts.append("%s ?" % nm); continue
        v, mpg, per40 = pval(T, n)
        v = max(0.0, v); tot += v
        parts.append("%s %.1f (%.0f min)" % (n, v, mpg))
    print("cbbOut: %s -%.1f pts (%s)" % (team.upper(), tot, "; ".join(parts)))


def top(team):
    D = load(); T = D["teams"].get(team.upper())
    if not T:
        print("not found"); return
    L = sorted(((pval(T, n), n) for n in T["p"]), reverse=True)[:8]
    for (v, mpg, per40), n in L:
        print("%-24s %5.1f pts  %4.1f min  %5.1f per40" % (n, v, mpg, per40))


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "update":
        update()
    elif a[0] == "value":
        value(a[1], a[2:])
    elif a[0] == "top":
        top(a[1])
