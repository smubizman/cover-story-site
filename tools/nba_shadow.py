"""NBA rating shadow (rule A190). Tracking only: never posts a pick, a star or a card.

Our own NBA team rating, v0 (claude/own-model/nba-rating-v0-2026-12-06.md): ridge
regression on game margins (capped at +/-30), 60-day half-life, home edge fitted,
refit on every game day. The injury part of v0 was dropped (it added nothing).

Usage:  python3 -I nba_shadow.py <current nbaShadow.json or -> <out.json> [lines.json]
  current  the saved dash/nbaShadow record (or - when it does not exist yet)
  out      file to write back to dash/nbaShadow with a "set"
  lines    optional {"AWY@HOM": home_spread, ...} (Pinnacle lines the run already has);
           games without one use ESPN's listed spread, labeled.
It downloads ESPN's free NBA scoreboards (last season and this season), adds today's
games (Central date) with our margin, side and edge vs the line, grades earlier rows
whose games are final (ATS at the logged line), keeps the last 400 rows and prints one
summary line starting "nbaShadow:".
"""
import json, sys, datetime as dt, urllib.request, gzip, concurrent.futures as cf
try:
    from zoneinfo import ZoneInfo
    CT = ZoneInfo("America/Chicago")
except Exception:
    CT = dt.timezone(dt.timedelta(hours=-6))

SB = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates={}"
SEASONS = [("2025-10-21", "2026-04-12"), ("2026-10-20", None)]


def get(u):
    for _ in range(3):
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers={"Accept-Encoding": "gzip"}), timeout=30)
            b = r.read()
            if b[:2] == b"\x1f\x8b":
                b = gzip.decompress(b)
            return json.loads(b)
        except Exception:
            pass
    return None


def day_events(d):
    sb = get(SB.format(d.strftime("%Y%m%d"))) or {}
    out = []
    for e in sb.get("events", []):
        try:
            c = e["competitions"][0]
            cs = {x["homeAway"]: x for x in c["competitors"]}
            st = e.get("season", {}).get("type")
            if st not in (2, None):
                continue
            g = {"id": e["id"], "date": d.isoformat(), "start": e.get("date"),
                 "home": cs["home"]["team"]["abbreviation"], "away": cs["away"]["team"]["abbreviation"],
                 "neutral": bool(c.get("neutralSite")),
                 "done": bool(e["status"]["type"].get("completed")),
                 "hs": int(cs["home"].get("score") or 0), "as": int(cs["away"].get("score") or 0)}
            od = (c.get("odds") or [{}])[0]
            sp = od.get("spread")
            if sp is not None:
                # ESPN "spread" is the home team's line when details names the home favorite
                det = str(od.get("details") or "")
                try:
                    v = float(sp)
                    if det and det.split()[0] == g["away"] and v < 0:
                        v = -v
                    g["espnHome"] = v
                except Exception:
                    pass
            out.append(g)
        except Exception:
            continue
    return out


def pull(today):
    days = []
    for a, b in SEASONS:
        d = dt.date.fromisoformat(a)
        end = dt.date.fromisoformat(b) if b else today
        while d <= end:
            days.append(d)
            d += dt.timedelta(days=1)
    with cf.ThreadPoolExecutor(8) as ex:
        res = list(ex.map(day_events, days))
    G = [g for r in res for g in r]
    return G


def season(d):
    return d[:4] if d[5:7] >= "08" else str(int(d[:4]) - 1)


def fit(hist, teams, lam=8.0):
    import numpy as np
    ix = {t: i for i, t in enumerate(teams)}
    T = len(teams)
    n = len(hist)
    X = np.zeros((n, T + 1)); y = np.zeros(n); w = np.zeros(n)
    d0 = dt.date.fromisoformat(hist[-1]["date"])
    for i, g in enumerate(hist):
        X[i, ix[g["home"]]] = 1; X[i, ix[g["away"]]] = -1; X[i, T] = 0 if g["neutral"] else 1
        y[i] = max(-30, min(30, g["hs"] - g["as"]))
        w[i] = 0.5 ** ((d0 - dt.date.fromisoformat(g["date"])).days / 60)
    A = X.T @ (X * w[:, None]) + lam * np.diag([1] * T + [0.01])
    coef = np.linalg.solve(A, X.T @ (w * y))
    return {t: coef[ix[t]] for t in teams}, coef[T]


def main():
    cur, outp = sys.argv[1], sys.argv[2]
    lines = json.load(open(sys.argv[3])) if len(sys.argv) > 3 and sys.argv[3] != "-" else {}
    rec = {} if cur == "-" else json.load(open(cur))
    rec = rec.get("data", rec)
    rows = list(rec.get("rows") or [])
    now = dt.datetime.now(CT)
    today = now.date()
    G = pull(today)
    done = [g for g in G if g["done"] and g["date"] < today.isoformat()]
    done.sort(key=lambda g: (g["date"], g["id"]))
    s = season(today.isoformat())
    H = [g for g in done if season(g["date"]) == s]
    if len(H) < 150:
        H = done[-1230:]
    if len(H) < 150:
        print("nbaShadow: not enough finished games to fit (%d)" % len(H)); sys.exit(1)
    teams = sorted({g["home"] for g in H} | {g["away"] for g in H})
    R, home_edge = fit(H, teams)
    have = {(r.get("date"), r.get("game")) for r in rows}
    added = 0
    for g in G:
        if g["date"] != today.isoformat() or g["done"]:
            continue
        try:
            if dt.datetime.fromisoformat(str(g["start"]).replace("Z", "+00:00")) <= now:
                continue  # already started: log only games before tip
        except Exception:
            pass
        if g["home"] not in R or g["away"] not in R:
            continue
        key = g["away"] + "@" + g["home"]
        game = g["away"] + " @ " + g["home"]
        if (g["date"], game) in have:
            continue
        ours = R[g["home"]] - R[g["away"]] + (0 if g["neutral"] else home_edge)  # home margin
        if key in lines:
            line, src = float(lines[key]), "Pinnacle"
        elif "espnHome" in g:
            line, src = g["espnHome"], "ESPN listed"
        else:
            line, src = None, "none"
        row = {"date": g["date"], "game": game, "a": g["away"], "h": g["home"], "start": g["start"],
               "ours": round(float(ours), 1), "at": now.strftime("%Y-%m-%dT%H:%M:%S%z")}
        if line is not None:
            edge = ours + line  # >0 means home covers by our number
            row.update({"line": line, "src": src, "edge": round(float(edge), 1),
                        "side": g["home"] if edge > 0 else g["away"]})
        rows.append(row)
        added += 1
    fin = {(g["date"], g["away"] + " @ " + g["home"]): g for g in G if g["done"]}
    graded = 0
    for r in rows:
        if r.get("res") or r.get("line") is None:
            continue
        g = fin.get((r.get("date"), r.get("game")))
        if not g:
            continue
        m = g["hs"] - g["as"] + r["line"]
        home_res = "W" if m > 0 else "L" if m < 0 else "P"
        r["final"] = "%s %d-%d %s" % (g["away"], g["as"], g["hs"], g["home"])
        r["res"] = home_res if r["side"] == g["home"] else {"W": "L", "L": "W", "P": "P"}[home_res]
        graded += 1
    rows = rows[-400:]
    gr = [r for r in rows if r.get("res") in ("W", "L")]
    w = sum(1 for r in gr if r["res"] == "W")
    big = [r for r in gr if abs(r.get("edge", 0)) >= 2]
    wb = sum(1 for r in big if r["res"] == "W")
    out = {"note": "A190 NBA rating shadow (tracking only, never shown or posted)", "asOf": now.strftime("%a %m/%d %I:%M %p CT"),
           "homeEdge": round(float(home_edge), 2), "games": len(H), "rows": rows,
           "summary": {"graded": len(gr), "w": w, "l": len(gr) - w, "edge2": {"w": wb, "l": len(big) - wb}}}
    json.dump(out, open(outp, "w"), separators=(",", ":"))
    print("nbaShadow: fit on %d games, added %d today, graded %d, record %d-%d (edge 2+: %d-%d)"
          % (len(H), added, graded, w, len(gr) - w, wb, len(big) - wb))


if __name__ == "__main__":
    main()
