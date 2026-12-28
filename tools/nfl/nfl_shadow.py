"""NFL own-rating shadow (rule A214, Scott OK Mon Dec 28 2026 8:53 AM). Tracking only: never posts a pick,
a star, a card, a lean or a tag, and is never shown in the app.

Our own NFL rating from free nflverse play-by-play: each team's offense and defense EPA per play and success
rate (garbage time removed: win chance 5-95%), decayed 0.92 per game and regressed 65% each offseason, plus a
starting-QB passing EPA term and home field. Weights (W below) were fitted once on 2014-2023 seasons and are
fixed; held back 2024-25: gap 3+ 95-92, gap 4.5+ 38-35. History (claude/research/own-model-research-2026-12-28.md): gap 4.5+ from the close covered ~55% in
both halves in one build and 52-55% in a separate re-check (near-miss). This shadow tests it on new games.

Usage:  python3 -I nfl_shadow.py <current nflShadow.json or -> <out.json> [lines.json]
  lines  optional {"AWY@HOM": home_spread} with the line the run posted (negative = home favored);
         games without one use nflverse's spread_line, labeled "nflverse".
Prints one summary line starting "nflShadow:".
"""
import csv, gzip, io, json, math, sys, urllib.request, datetime as dt
from collections import defaultdict

REL = "https://github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_{}.csv.gz"
GAMES = "https://github.com/nflverse/nflverse-data/releases/download/schedules/games.csv"
DECAY, CARRY = 0.92, 0.35
W = {"epa": 11.845, "sr": 29.144, "qb": 16.541, "home": -0.826, "newqb_h": -1.713, "newqb_a": 0.27, "const": 2.922}


def fetch(u, gz=False):
    for _ in range(3):
        try:
            b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read()
            return gzip.decompress(b).decode("utf-8", "replace") if gz else b.decode("utf-8", "replace")
        except Exception:
            pass
    return None


def team_games(text):
    """Per (game_id, team): plays, offense EPA/play, pass EPA/play, success rate, starting passer."""
    acc = defaultdict(lambda: [0, 0.0, 0, 0.0, 0.0]); qbs = defaultdict(lambda: defaultdict(int)); dfn = {}
    for r in csv.DictReader(io.StringIO(text)):
        if not r.get("epa") or not r.get("posteam"): continue
        if r.get("pass") != "1" and r.get("rush") != "1": continue
        try:
            wp = float(r["wp"]); e = float(r["epa"])
        except Exception:
            continue
        if not 0.05 < wp < 0.95: continue
        k = (r["game_id"], r["posteam"]); a = acc[k]; dfn[k] = r["defteam"]
        a[0] += 1; a[1] += e; a[4] += float(r.get("success") or 0)
        if r.get("pass") == "1": a[2] += 1; a[3] += e
        if r.get("qb_dropback") == "1" and r.get("passer_player_id"): qbs[k][r["passer_player_id"]] += 1
    out = {}
    for k, a in acc.items():
        q = max(qbs[k].items(), key=lambda x: x[1])[0] if qbs[k] else None
        out[k] = dict(plays=a[0], epa=a[1] / a[0], pepa=(a[3] / a[2]) if a[2] else None, sr=a[4] / a[0], qb=q, opp=dfn[k])
    return out


class R:
    def __init__(s): s.v = defaultdict(lambda: [0.0, 0.0])
    def get(s, k): x = s.v[k]; return x[0] / x[1] if x[1] > 0 else 0.0
    def n(s, k): return s.v[k][1]
    def add(s, k, val, w): x = s.v[k]; x[0] = x[0] * DECAY + val * w; x[1] = x[1] * DECAY + w
    def carry(s, k): s.v[k][0] *= CARRY; s.v[k][1] *= CARRY


def walk(sched, TG):
    """Yields (game_row, features or None) in date order; updates ratings after each finished game."""
    off, dfn, sro, srd, qbr = R(), R(), R(), R(), R(); seas = {}; lastqb = {}
    for g in sorted(sched, key=lambda r: (r["gameday"], r["gametime"])):
        yr = int(g["season"]); h, a = g["home_team"], g["away_team"]
        for t in (h, a):
            if seas.get(t) != yr:
                for x in (off, dfn, sro, srd): x.carry(t)
                seas[t] = yr
        th, ta = TG.get((g["game_id"], h)), TG.get((g["game_id"], a))
        feats = None
        if min(off.n(h), off.n(a)) > 3:
            def qv(t, q):
                if not q: q = lastqb.get(t)
                return qbr.get(q) if q and qbr.n(q) > 3 else -0.05
            qh = th["qb"] if th else lastqb.get(h); qa = ta["qb"] if ta else lastqb.get(a)
            feats = dict(epa=off.get(h) + dfn.get(a) - off.get(a) - dfn.get(h), sr=sro.get(h) + srd.get(a) - sro.get(a) - srd.get(h),
                         qb=qv(h, qh) - qv(a, qa), home=0 if g["location"] == "Neutral" else 1,
                         newqb_h=1 if (th and lastqb.get(h) and th["qb"] != lastqb.get(h)) else 0,
                         newqb_a=1 if (ta and lastqb.get(a) and ta["qb"] != lastqb.get(a)) else 0)
        yield g, feats
        if th and ta:
            for t, o, x in ((h, a, th), (a, h, ta)):
                w = x["plays"] / 60
                off.add(t, x["epa"], w); dfn.add(o, x["epa"], w); sro.add(t, x["sr"], w); srd.add(o, x["sr"], w)
                if x["qb"] and x["pepa"] is not None: qbr.add(x["qb"], x["pepa"], 1.0)
                lastqb[t] = x["qb"]


def pred(f): return W["const"] + sum(W[k] * f[k] for k in ("epa", "sr", "qb", "home", "newqb_h", "newqb_a"))


def main():
    cur = json.load(open(sys.argv[1])) if sys.argv[1] != "-" else {}
    lines = json.load(open(sys.argv[3])) if len(sys.argv) > 3 and sys.argv[3] != "-" else {}
    sched_txt = fetch(GAMES)
    if not sched_txt: print("nflShadow: schedule download failed"); sys.exit(1)
    sched = list(csv.DictReader(io.StringIO(sched_txt)))
    today = dt.date.today(); yr = today.year if today.month >= 8 else today.year - 1
    TG = {}
    for y in (yr - 1, yr):
        t = fetch(REL.format(y), gz=True)
        if not t: print("nflShadow: play-by-play %d download failed" % y); sys.exit(1)
        TG.update(team_games(t))
    sched = [g for g in sched if int(g["season"]) in (yr - 1, yr) and g["game_type"] in ("REG", "WC", "DIV", "CON", "SB")]
    rows = {r["key"]: r for r in cur.get("rows", [])}
    added = graded = 0
    for g, f in walk(sched, TG):
        if f is None or int(g["season"]) != yr: continue
        key = g["away_team"] + "@" + g["home_team"] + ":" + g["gameday"]
        gd = dt.date.fromisoformat(g["gameday"])
        if key not in rows and not g["result"] and 0 <= (gd - today).days <= 7:
            p = pred(f); ln = lines.get(g["away_team"] + "@" + g["home_team"])
            src = "posted" if ln is not None else "nflverse"
            if ln is None and g["spread_line"]: ln = -float(g["spread_line"])  # nflverse: + = home favored
            if ln is None: continue
            gap = p - (-ln)
            rows[key] = dict(key=key, season=yr, week=int(g["week"]), own_home_margin=round(p, 1), line=ln, line_src=src,
                             gap=round(gap, 1), side=g["home_team"] if gap > 0 else g["away_team"], logged=today.isoformat())
            added += 1
        r = rows.get(key)
        if r and "res" not in r and g["result"]:
            m = int(g["result"]); hs = 1 if r["gap"] > 0 else -1
            v = hs * m + (r["line"] if hs > 0 else -r["line"]); r["res"] = "W" if v > 0 else ("L" if v < 0 else "P")
            if g["spread_line"]:
                cl = -float(g["spread_line"]); v2 = hs * m + (cl if hs > 0 else -cl); r["close"] = cl
                r["res_close"] = "W" if v2 > 0 else ("L" if v2 < 0 else "P")
            graded += 1
    R_ = sorted(rows.values(), key=lambda r: r["key"].split(":")[1])[-400:]
    def rec(cut, k="res"):
        G = [r for r in R_ if abs(r["gap"]) >= cut and r.get(k) in ("W", "L")]
        return sum(r[k] == "W" for r in G), sum(r[k] == "L" for r in G)
    s = {c: rec(c) for c in (0, 3, 4.5)}; sc = {c: rec(c, "res_close") for c in (0, 3, 4.5)}
    out = dict(asOf=dt.datetime.now().isoformat(timespec="minutes"), note="A214 NFL own-rating shadow (tracking only, never shown or posted)",
               summary={str(c): {"w": s[c][0], "l": s[c][1], "close_w": sc[c][0], "close_l": sc[c][1]} for c in s}, rows=R_)
    json.dump(out, open(sys.argv[2], "w"), separators=(",", ":"))
    print("nflShadow: added %d, graded %d; all %d-%d, gap 3+ %d-%d, gap 4.5+ %d-%d (at the close: 4.5+ %d-%d)"
          % (added, graded, *s[0], *s[3], *s[4.5], *sc[4.5]))


if __name__ == "__main__":
    main()
