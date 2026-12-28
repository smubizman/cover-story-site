"""Soccer $0 tracker (rule A215, Scott OK Mon Dec 28 2026 8:53 AM). Tracking only: never a pick, card or lean.

Idea: in the top five European leagues, home teams favored by 1.5+ goals on Pinnacle's closing Asian handicap
have been overpriced: the AWAY side returned +9.2% (532 bets, 2021-22 to 2023-24) and +5.8% (269, 2024-25 on);
every home favorite -3.3% / -5.8% (claude/research/own-model-research-2026-12-28.md; re-checked).
This grades the idea on the current season from football-data.co.uk (free; Pinnacle closing AH + odds),
settled at Pinnacle's closing price, or the market-average closing price where football-data no longer
carries Pinnacle (since mid 2025-26), plus the best price; quarter lines split. At average prices the idea was
+8.1% early but -0.4% on the 420 most recent bets (best price +3.0%), so it may already be fading. Also reports the 1.25 and 1.75 neighbours.

Usage: python3 -I home_fav_tracker.py <out.json>     (season = the one running now; prints "socHomeFav:")
"""
import csv, io, json, sys, urllib.request, datetime as dt

LEAGUES = {"E0": "Premier League", "SP1": "La Liga", "I1": "Serie A", "D1": "Bundesliga", "F1": "Ligue 1"}


def settle(margin, line, odds):
    def one(l):
        v = margin + l
        return (odds - 1) if v > 0.01 else (-1 if v < -0.01 else 0)
    if abs((line * 4) % 2 - 1) < 1e-9:
        return (one(line - 0.25) + one(line + 0.25)) / 2
    return one(line)


def main():
    t = dt.date.today(); y = t.year if t.month >= 7 else t.year - 1
    code = "%02d%02d" % (y % 100, (y + 1) % 100)
    rows = []; miss = []
    for L in LEAGUES:
        try:
            txt = urllib.request.urlopen("https://football-data.co.uk/mmz4281/%s/%s.csv" % (code, L), timeout=60).read().decode("latin-1")
        except Exception:
            miss.append(L); continue
        for r in csv.DictReader(io.StringIO(txt)):
            try:
                ah = float(r["AHCh"]); hg = int(r["FTHG"]); ag = int(r["FTAG"])
                src = "Pinnacle" if r.get("PCAHA") else "average"
                oa = float(r.get("PCAHA") or r["AvgCAHA"]); ob = float(r.get("MaxCAHA") or oa)
            except Exception:
                continue
            rows.append(dict(L=L, date=r["Date"], home=r["HomeTeam"], away=r["AwayTeam"], ah=ah, odds=oa, src=src, pl=settle(ag - hg, -ah, oa), pl_best=settle(ag - hg, -ah, ob)))
    def grp(cut):
        G = [r for r in rows if r["ah"] <= cut]
        w = sum(r["pl"] > 0 for r in G); l = sum(r["pl"] < 0 for r in G)
        return dict(n=len(G), w=w, l=l, roi=round(100 * sum(r["pl"] for r in G) / len(G), 1) if G else 0.0,
                    roi_best=round(100 * sum(r["pl_best"] for r in G) / len(G), 1) if G else 0.0)
    out = dict(asOf=t.isoformat(), season=code, note="A215 soccer tracker: away side vs home favorite 1.5+ at Pinnacle close (tracking only)",
               main=grp(-1.5), near={"-1.25": grp(-1.25), "-1.75": grp(-1.75)}, missing=miss,
               bets=[r for r in rows if r["ah"] <= -1.5][-200:])
    json.dump(out, open(sys.argv[1], "w"), separators=(",", ":"))
    m = out["main"]
    print("socHomeFav: %s season, %d bets, %d-%d, ROI %+.1f%% at the closing price (best price %+.1f%%; neighbours -1.25: %+.1f%%, -1.75: %+.1f%%)%s"
          % (code, m["n"], m["w"], m["l"], m["roi"], m["roi_best"], out["near"]["-1.25"]["roi"], out["near"]["-1.75"]["roi"], (" · missing " + ",".join(miss)) if miss else ""))


if __name__ == "__main__":
    main()
