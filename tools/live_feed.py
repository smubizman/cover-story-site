"""Backup live-scores feed for the Cover Story website (runs on GitHub every 5 minutes).

Usage: python3 tools/live_feed.py <out_file>
Writes {at, asOf, boards:{sport:{events:[...]}}} with in-progress and final games from
ESPN's free scoreboards (yesterday and today, Central time). The website reads it only
when a browser cannot reach ESPN itself (a VPN or network filter). No keys needed.
"""
import json, os, sys, urllib.request, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from live_watch import PATH, EXTRA, CT, NOW, as_of, trim_event

SOCCER = ["eng.1", "esp.1", "ita.1", "ger.1", "fra.1", "usa.1"]


def get(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=25) as r:
            return json.load(r).get("events", [])
    except Exception as e:
        print("WARN", u, e)
        return None


def main():
    out = sys.argv[1]
    today = NOW.astimezone(CT)
    days = [(today - dt.timedelta(days=1)).strftime("%Y%m%d"), today.strftime("%Y%m%d")]
    boards, ok = {}, 0
    jobs = [(sp, "https://site.api.espn.com/apis/site/v2/sports/%s/scoreboard?dates=%s%s" % (p, d, EXTRA.get(sp, "")))
            for sp, p in PATH.items() for d in days]
    jobs += [("soc", "https://site.api.espn.com/apis/site/v2/sports/soccer/%s/scoreboard?dates=%s" % (l, d))
             for l in SOCCER for d in days]
    for sp, u in jobs:
        evs = get(u)
        if evs is None:
            continue
        ok += 1
        keep = [trim_event(e) for e in evs if ((e.get("status") or {}).get("type") or {}).get("state") in ("in", "post")]
        b = boards.setdefault(sp, {"events": []})
        ids = {e["id"] for e in b["events"]}
        b["events"] += [e for e in keep if e["id"] not in ids]
    if ok < len(jobs) // 2:
        sys.exit("too many ESPN requests failed (%d of %d worked)" % (ok, len(jobs)))
    boards = {k: v for k, v in boards.items() if v["events"]}
    with open(out, "w") as f:
        json.dump({"at": NOW.isoformat().replace("+00:00", "Z"), "asOf": as_of(), "src": "github", "boards": boards}, f, separators=(",", ":"))
    print("live.json:", {k: len(v["events"]) for k, v in boards.items()}, "asOf", as_of())


if __name__ == "__main__":
    main()
