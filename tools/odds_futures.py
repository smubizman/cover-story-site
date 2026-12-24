"""Team futures prices from The Odds API (v1448, Scott OK Thu Dec 24 2026 3:04 AM: daily pull in the 3:45 PM pre-build).
Usage: ODDS_KEY_FILE=<file holding the key> python3 tools/odds_futures.py OUT.json
Reads the key from that file, never prints it. Pinnacle first (regions=eu), else the US books (DraftKings first).
About 6-12 credits a run. Prints markets found and credits left."""
import json, os, sys, urllib.request, urllib.error
k = open(os.environ["ODDS_KEY_FILE"]).read().strip()
M = [("nfl", "americanfootball_nfl_super_bowl_winner", "NFL · Super Bowl winner"), ("nba", "basketball_nba_championship_winner", "NBA · Champion"),
     ("nhl", "icehockey_nhl_championship_winner", "NHL · Stanley Cup"), ("cbb", "basketball_ncaab_championship_winner", "College basketball · National champion"),
     ("cfb", "americanfootball_ncaaf_championship_winner", "College football · National champion"), ("golf", "golf_masters_tournament_winner", "Golf · The Masters")]
out, rem = {}, "?"
for sp, key, title in M:
    for q in ("regions=eu&bookmakers=pinnacle", "regions=us"):
        try:
            r = urllib.request.urlopen(f"https://api.the-odds-api.com/v4/sports/{key}/odds?{q}&markets=outrights&oddsFormat=american&apiKey={k}", timeout=30)
            ev = json.load(r); rem = r.headers.get("x-requests-remaining", rem)
        except urllib.error.HTTPError as e:
            print(sp, "HTTP", e.code); continue
        bks = [b for e in ev for b in e.get("bookmakers", [])]
        if not bks: continue
        b = ([x for x in bks if x["key"] == "pinnacle"] or [x for x in bks if x["key"] == "draftkings"] or bks)[0]
        out[sp] = {"title": title, "book": b["title"], "ends": ev[0].get("commence_time", ""), "rows": [{"n": o["name"], "p": o["price"]} for o in b["markets"][0]["outcomes"]]}
        break
json.dump(out, open(sys.argv[1], "w"))
print("odds futures:", {s: len(v["rows"]) for s, v in out.items()}, "credits left", rem)
