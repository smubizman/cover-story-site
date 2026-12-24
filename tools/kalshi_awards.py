"""Award futures prices from Kalshi's public market data (free, no key). v1448 (Scott OK Thu Dec 24 2026 2:07 AM: "go on the awards").
Usage: python3 tools/kalshi_awards.py OUT.json  -> same shape tools/make_futures.py reads ({sp:{title,book,ends,rows:[{n,p}]}}).
Price shown = Kalshi's ask (what a buyer pays) as American odds; make_futures.py removes the spread for the fair chance."""
import json, sys, time, urllib.request, urllib.error
B = "https://api.elections.kalshi.com/trade-api/v2"
S = [("nflmvp", "KXNFLMVP", "NFL · MVP"), ("sbmvp", "KXNFLSBMVP", "NFL · Super Bowl MVP"), ("nbamvp", "KXNBAMVP", "NBA · MVP"), ("nhlmvp", "KXNHLHART", "NHL · Hart Trophy (MVP)")]
def get(u):
    for i in range(7):
        try: return json.load(urllib.request.urlopen(u, timeout=25))
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(12*(i+1)); continue
            raise
    return {}
def amer(c):
    c = min(max(c, 0.01), 0.99)
    return round(100*(1-c)/c) if c < 0.5 else -round(100*c/(1-c))
out = {}
for sp, ser, title in S:
    ev = get(f"{B}/events?series_ticker={ser}&status=open").get("events", [])
    time.sleep(3)
    if not ev: print(sp, "no open event"); continue
    e = ev[0]
    ms = get(f"{B}/markets?event_ticker={e['event_ticker']}&limit=200").get("markets", [])
    time.sleep(3)
    rows = []
    for m in ms:
        if m.get("status") not in ("active", "open"): continue
        ask = float(m.get("yes_ask_dollars") or 0); bid = float(m.get("yes_bid_dollars") or 0); last = float(m.get("last_price_dollars") or 0)
        px = ask if ask > 0 else last
        if px <= 0 or px >= 1: continue
        if bid <= 0 and last < 0.02: continue  # nobody is trading this name
        rows.append({"n": m.get("yes_sub_title") or m.get("title"), "p": amer(px)})
    out[sp] = {"title": title, "book": "Kalshi", "ends": e.get("strike_date") or "", "rows": rows}
    print(sp, e["event_ticker"], len(rows))
json.dump(out, open(sys.argv[1], "w"))
