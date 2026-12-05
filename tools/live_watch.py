#!/usr/bin/env python3
"""Live scores for the Cover Story dashboard (score watcher helper).

Usage: python3 -I live_watch.py <saved_dir> <out_dir>

<saved_dir> holds documents as ArtifactData saves them with out_dir:
  picks/<sport>.json (nfl, cfb, nba, nhl, cbb, mlb), dash/buyStrip.json, dash/betsStrip.json
For every document whose live data changed it writes <out_dir>/<collection>__<doc>.json
holding the WHOLE document (all fields, as read) with only these fields changed:
  picks rows:      `live` = {a, h, detail, asOf, poss, dd, rz} for started, ungraded rows
  buyStrip cards:  state "in" and game {a, h, detail, asOf, poss, dd, rz} (other game keys kept)
  betsStrip bets:  state "in", away.score, home.score, detail, asOf, poss, dd, rz
Finals get detail "Final" (rows) / "Final · grading soon" (cards, bets); nothing is graded.
It prints one line per document and a summary line:
  SUMMARY in_progress=N changed=M next_start_min=K|none
Never guesses: a game is matched only when both teams match one ESPN event in the same order.
"""
import json, os, re, sys, urllib.request, datetime as dt

PATH = {"nfl": "football/nfl", "cfb": "football/college-football", "nba": "basketball/nba",
        "nhl": "hockey/nhl", "cbb": "basketball/mens-college-basketball", "mlb": "baseball/mlb"}
EXTRA = {"cfb": "&groups=80&limit=400", "cbb": "&groups=50&limit=400"}
NOW = dt.datetime.now(dt.timezone.utc)
try:
    from zoneinfo import ZoneInfo
    CT = ZoneInfo("America/Chicago")
except Exception:  # pragma: no cover
    CT = dt.timezone(dt.timedelta(hours=-6))


def ts(s):
    try:
        return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except Exception:
        return None


def enz(x):
    return re.sub(r"[^a-z0-9]", "", str(x or "").lower())


def strip_tags(h):
    return re.sub(r"<[^>]*>", "", re.sub(r'<span class="ap">[^<]*</span>', "", str(h or "")))


def as_of():
    t = NOW.astimezone(CT)
    return t.strftime("%I:%M %p").lstrip("0")


_SB = {}


def board(sp, ymd):
    k = (sp, ymd)
    if k not in _SB:
        u = "https://site.api.espn.com/apis/site/v2/sports/%s/scoreboard?dates=%s%s" % (PATH[sp], ymd, EXTRA.get(sp, ""))
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=25) as r:
                _SB[k] = json.load(r).get("events", [])
        except Exception as e:
            print("WARN scoreboard %s %s failed: %s" % (sp, ymd, e))
            _SB[k] = []
    return _SB[k]


def trim_event(ev):
    comp = (ev.get("competitions") or [{}])[0]
    cs = []
    for c in comp.get("competitors", []):
        t = c.get("team", {})
        cs.append({"homeAway": c.get("homeAway"), "id": c.get("id"), "score": c.get("score"),
                   "team": {k: t.get(k) for k in ("id", "abbreviation", "location", "shortDisplayName", "displayName", "name") if t.get(k)},
                   "linescores": [{"value": q.get("value")} for q in (c.get("linescores") or [])],
                   "statistics": [q for q in (c.get("statistics") or []) if q.get("name") == "saves"],
                   "records": (c.get("records") or [])[:1]})
    sit = comp.get("situation") or {}
    st = ev.get("status") or {}
    return {"id": ev.get("id"), "date": ev.get("date"),
            "status": {"period": st.get("period"), "displayClock": st.get("displayClock"),
                       "type": {k: (st.get("type") or {}).get(k) for k in ("state", "name", "shortDetail", "detail", "description", "completed")}},
            "competitions": [{"competitors": cs, "neutralSite": comp.get("neutralSite"),
                              "broadcasts": comp.get("broadcasts") or [],
                              "situation": {k: sit.get(k) for k in ("possession", "downDistanceText", "isRedZone", "lastPlay") if k in sit}}]}


def names(c):
    t = c.get("team", {})
    return {enz(v) for v in (t.get("abbreviation"), t.get("location"), t.get("shortDisplayName"),
                              t.get("displayName"), t.get("name")) if v}


def find(sp, start, keys_a, keys_h):
    """keys_a/keys_h: sets of normalized names for away/home. Returns the one matching event or None."""
    t = ts(start)
    if not t or sp not in PATH:
        return None
    hits = []
    for d in {(t - dt.timedelta(hours=6)).astimezone(CT).strftime("%Y%m%d"), t.astimezone(CT).strftime("%Y%m%d")}:
        for ev in board(sp, d):
            comp = (ev.get("competitions") or [{}])[0]
            cs = {c.get("homeAway"): c for c in comp.get("competitors", [])}
            if "home" not in cs or "away" not in cs:
                continue
            et = ts(ev.get("date"))
            if not et or abs((et - t).total_seconds()) > 3 * 3600:
                continue
            if names(cs["away"]) & keys_a and names(cs["home"]) & keys_h:
                if ev.get("id") not in [h.get("id") for h in hits]:
                    hits.append(ev)
    return hits[0] if len(hits) == 1 else None


def word_period(sp, n):
    n = int(n or 0)
    if sp == "nhl":
        return {1: "1st period", 2: "2nd period", 3: "3rd period"}.get(n, "OT")
    if sp in ("nfl", "cfb", "nba"):
        return {1: "1st quarter", 2: "2nd quarter", 3: "3rd quarter", 4: "4th quarter"}.get(n, "OT")
    if sp == "cbb":
        return {1: "1st half", 2: "2nd half"}.get(n, "OT")
    if sp == "mlb":
        return "Inning %d" % n
    return ""


def live_of(sp, ev):
    """Returns (state, block) where state is 'in', 'post' or 'pre'."""
    comp = (ev.get("competitions") or [{}])[0]
    st = (ev.get("status") or comp.get("status") or {})
    ty = st.get("type", {})
    state = ty.get("state", "pre")
    if state == "pre":
        return "pre", None
    cs = {c.get("homeAway"): c for c in comp.get("competitors", [])}
    try:
        a, h = int(float(cs["away"].get("score"))), int(float(cs["home"].get("score")))
    except Exception:
        return "pre", None
    if state == "post":
        det = "Final"
        sd = str(ty.get("shortDetail") or "")
        if "OT" in sd or "SO" in sd:
            det = "Final/" + ("SO" if "SO" in sd else "OT")
    else:
        if ty.get("name") == "STATUS_HALFTIME" or "half" in str(ty.get("description", "")).lower() and "time" in str(ty.get("description", "")).lower():
            det = "Halftime"
        else:
            p = word_period(sp, st.get("period"))
            clk = str(st.get("displayClock") or "")
            det = (p + (" · " + clk if clk and clk not in ("0:00", "0.0") and sp != "mlb" else "")) or str(ty.get("shortDetail") or "Live")
            if ty.get("name") == "STATUS_END_PERIOD":
                det = "End of " + p
    poss, dd, rz = "", "", False
    sit = comp.get("situation") or {}
    if state == "in" and sp in ("nfl", "cfb") and sit.get("possession"):
        pid = str(sit.get("possession"))
        if str(cs["away"].get("id")) == pid:
            poss = "a"
        elif str(cs["home"].get("id")) == pid:
            poss = "h"
        if poss:
            dd = str(sit.get("downDistanceText") or "")
            rz = bool(sit.get("isRedZone"))
    return state, {"a": a, "h": h, "detail": det, "asOf": as_of(), "poss": poss, "dd": dd, "rz": rz}


def team_keys(obj, fallback=""):
    k = set()
    if isinstance(obj, dict):
        for f in ("abbr", "name", "short", "location"):
            if obj.get(f):
                k.add(enz(obj[f]))
    elif obj:
        k.add(enz(obj))
    if fallback:
        k.add(enz(fallback))
    k.discard("")
    return k


def load(p):
    with open(p) as f:
        d = json.load(f)
    return d


def fields(d):
    # ArtifactData out_dir files hold the fields directly; tolerate a {"json":...} or {"data":...} wrapper.
    return d


def main():
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    inprog = 0
    changed = 0
    soon = None

    def note_future(start):
        nonlocal soon
        t = ts(start)
        if t and t > NOW:
            m = (t - NOW).total_seconds() / 60
            soon = m if soon is None else min(soon, m)

    # picks rows
    for sp in PATH:
        p = os.path.join(src, "picks", sp + ".json")
        if not os.path.exists(p):
            continue
        doc = load(p)
        rows = doc.get("rows") or []
        ch = 0
        for r in rows:
            if not isinstance(r, dict) or not r.get("start"):
                continue
            chip = (r.get("result") or {}).get("chip") if isinstance(r.get("result"), dict) else None
            if chip and chip != "Pending":
                continue
            t = ts(r["start"])
            if not t:
                continue
            if t > NOW:
                note_future(r["start"])
                continue
            if (NOW - t).total_seconds() > 6 * 3600:
                continue
            g = strip_tags(r.get("gameHtml"))
            parts = [x.strip() for x in re.split(r"\s+@\s+|\s+vs\.?\s+", g) if x.strip()]
            ka = team_keys(r.get("away"), parts[0] if len(parts) == 2 else "")
            kh = team_keys(r.get("home"), parts[1] if len(parts) == 2 else "")
            if not ka or not kh:
                continue
            ev = find(sp, r["start"], ka, kh)
            if not ev:
                continue
            state, blk = live_of(sp, ev)
            if not blk:
                continue
            if state == "in":
                inprog += 1
            old = r.get("live") or {}
            if any(old.get(k) != blk[k] for k in ("a", "h", "detail", "poss", "dd", "rz")):
                r["live"] = blk
                ch += 1
        if ch:
            with open(os.path.join(out, "picks__%s.json" % sp), "w") as f:
                json.dump(doc, f, separators=(",", ":"))
            changed += 1
        print("picks/%s: %d rows changed" % (sp, ch))

    # buyStrip cards
    p = os.path.join(src, "dash", "buyStrip.json")
    if os.path.exists(p):
        doc = load(p)
        J = doc.get("json")
        wrapped = isinstance(J, str)
        J = json.loads(J) if wrapped else (J or {})
        ch = 0
        for c in J.get("live") or []:
            if not isinstance(c, dict) or not c.get("start") or (c.get("game") or {}).get("wl") or c.get("state") == "post" or c.get("void"):
                continue
            sp = c.get("sport")
            t = ts(c["start"])
            if sp not in PATH or not t:
                continue
            if t > NOW:
                note_future(c["start"])
                continue
            if (NOW - t).total_seconds() > 6 * 3600:
                continue
            ev = find(sp, c["start"], team_keys(c.get("away")), team_keys(c.get("home")))
            if not ev:
                continue
            state, blk = live_of(sp, ev)
            if not blk:
                continue
            if state == "in":
                inprog += 1
            g = dict(c.get("game") or {})
            nb = dict(blk)
            if state == "post":
                nb["detail"] = "Final · grading soon"
                nb.update(poss="", dd="", rz=False)
            if any(g.get(k) != nb[k] for k in ("a", "h", "detail", "poss", "dd", "rz")) or c.get("state") != "in":
                g.update(nb)
                c["game"] = g
                c["state"] = "in"
                ch += 1
        if ch:
            doc["json"] = json.dumps(J) if wrapped else J
            with open(os.path.join(out, "dash__buyStrip.json"), "w") as f:
                json.dump(doc, f, separators=(",", ":"))
            changed += 1
        print("dash/buyStrip: %d cards changed" % ch)

    # betsStrip bets
    p = os.path.join(src, "dash", "betsStrip.json")
    if os.path.exists(p):
        doc = load(p)
        J = doc.get("json")
        wrapped = isinstance(J, str)
        J = json.loads(J) if wrapped else (J or {})
        ch = 0
        for b in J.get("bets") or []:
            if not isinstance(b, dict) or not b.get("start") or b.get("result") or b.get("state") == "post":
                continue
            sp = b.get("sport")
            t = ts(b["start"])
            if sp not in PATH or not t:
                continue
            if t > NOW:
                note_future(b["start"])
                continue
            if (NOW - t).total_seconds() > 6 * 3600:
                continue
            ev = find(sp, b["start"], team_keys(b.get("away")), team_keys(b.get("home")))
            if not ev:
                continue
            state, blk = live_of(sp, ev)
            if not blk:
                continue
            if state == "in":
                inprog += 1
            det = "Final · grading soon" if state == "post" else blk["detail"]
            new = {"a": str(blk["a"]), "h": str(blk["h"]), "detail": det}
            oldv = {"a": (b.get("away") or {}).get("score"), "h": (b.get("home") or {}).get("score"), "detail": b.get("detail")}
            if new != oldv or b.get("state") != "in":
                b["state"] = "in"
                b.setdefault("away", {})["score"] = new["a"]
                b.setdefault("home", {})["score"] = new["h"]
                b["detail"] = det
                b["asOf"] = blk["asOf"]
                b["poss"], b["dd"], b["rz"] = ("", "", False) if state == "post" else (blk["poss"], blk["dd"], blk["rz"])
                ch += 1
        if ch:
            doc["json"] = json.dumps(J) if wrapped else J
            with open(os.path.join(out, "dash__betsStrip.json"), "w") as f:
                json.dump(doc, f, separators=(",", ":"))
            changed += 1
        print("dash/betsStrip: %d bets changed" % ch)

    # live.json for the website's backup feed (used only when a browser cannot reach ESPN)
    boards = {}
    for (sp, ymd), evs in _SB.items():
        keep = [trim_event(e) for e in evs if ((e.get("status") or {}).get("type") or {}).get("state") in ("in", "post")]
        if keep:
            b = boards.setdefault(sp, {"events": []})
            ids = {e["id"] for e in b["events"]}
            b["events"] += [e for e in keep if e["id"] not in ids]
    with open(os.path.join(out, "live.json"), "w") as f:
        json.dump({"at": NOW.isoformat().replace("+00:00", "Z"), "asOf": as_of(), "boards": boards}, f, separators=(",", ":"))
    print("SUMMARY in_progress=%d changed=%d next_start_min=%s" % (inprog, changed, "none" if soon is None else int(soon)))


if __name__ == "__main__":
    main()
