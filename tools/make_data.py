#!/usr/bin/env python3
"""Build the public data file for the Cover Story site.

Usage: python3 tools/make_data.py <folder with dash/ and picks/ JSON files> <output data.json>

The input folder holds the dashboard records as saved by ArtifactData with out_dir
(dash/<doc>.json and picks/<doc>.json, each either {"json": {...}} or the bare fields).
Only an allowlist of records is copied into the public part, and every field about
the owner's own bets, stakes, prices paid or bankroll is removed. The script refuses
to write the file if anything that looks private is still present in the public part.

If keys.json exists beside index.html (made once by the owner on setup.html), the full,
unscrubbed data is ALSO added under "locked", encrypted so that only someone with the
owner's passcode can read it: a fresh AES-256-GCM key per build, wrapped with the
owner's RSA public key. No passcode or private key is ever needed here.
"""
import json, os, re, sys, glob, datetime, base64, subprocess

DASH_ALLOW = ["header", "buyStrip", "nextPicks", "radar", "recentPicks", "scorecard",
              "sportStatus", "stories", "apSummary", "power", "health", "bargain", "spicy", "fantasy", "pretend", "myGames", "futures"]  # futures: v1448 Game Room Futures board (prices + Cover Story tickets)
HEADER_KEEP = ["footer", "updated", "weekOf"]
DROP_KEYS = re.compile(r"^(mine|bet|bets|betsNet|betsStaked|betsTip|stake|stakeAmt|toWin|toWinAmt|paid|paidC|amt|own|"
                       r"bankroll|bankrollTip|change|changeUp|history0|allTime|allTimeUp|week|weekUp|weekNote|weekCount|"
                       r"owner|adj)$")
PRIVATE_TEXT = re.compile(r"robinhood|bankroll|my bet|your bet|scott|hensley|i paid|you paid", re.I)


def unwrap(d):
    # Dec 22: the newer database tool can save a record as {"data": {...}}; read through it too
    if isinstance(d, dict) and "data" in d and isinstance(d["data"], dict) and set(d.keys()) <= {"data", "version", "id", "updatedAt", "notice"}:
        d = d["data"]
    return d["json"] if isinstance(d, dict) and set(d.keys()) <= {"json", "version", "id"} and "json" in d else d


def scrub(o):
    if isinstance(o, dict):
        return {k: scrub(v) for k, v in o.items() if not DROP_KEYS.match(k)}
    if isinstance(o, list):
        return [scrub(v) for v in o]
    return o


def private_hits(o, path=""):
    hits = []
    if isinstance(o, dict):
        for k, v in o.items():
            hits += private_hits(v, path + "/" + k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            hits += private_hits(v, path + "/%d" % i)
    elif isinstance(o, str) and PRIVATE_TEXT.search(o):
        hits.append(path)
    return hits


def blank_private_strings(o):
    """Replace any free-text value that mentions the owner's bets or bankroll with an empty string."""
    if isinstance(o, dict):
        return {k: blank_private_strings(v) for k, v in o.items()}
    if isinstance(o, list):
        return [blank_private_strings(v) for v in o]
    if isinstance(o, str) and PRIVATE_TEXT.search(o):
        return ""
    return o


def full_snap(src):
    """Everything the private dashboard shows, unscrubbed (dash, picks, and The Arena's btm and surv if present)."""
    full = {"dash": {}, "picks": {}, "btm": {}, "surv": {}}
    for coll in ("dash", "picks", "btm", "surv"):
        for f in sorted(glob.glob(os.path.join(src, coll, "*.json"))):
            name = os.path.basename(f)[:-5]
            if coll == "picks" and name == "today":
                continue
            full[coll][name] = unwrap(json.load(open(f)))
    # the owner's saved favorite teams, bankroll adjustments and pinned games (nothing else from "ui")
    full["ui"] = {}
    for name in ("favs", "bank", "pins"):
        f = os.path.join(src, "ui", name + ".json")
        if os.path.exists(f):
            full["ui"][name] = unwrap(json.load(open(f)))
    return full


def lock(obj, keys):
    try:
        from cryptography.hazmat.primitives import hashes, serialization
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", "cryptography"], check=True)
        from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    pub = serialization.load_der_public_key(base64.b64decode(keys["pub"]))
    key, iv = os.urandom(32), os.urandom(12)
    ct = AESGCM(key).encrypt(iv, json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), None)
    wk = pub.encrypt(key, padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None))
    e = lambda x: base64.b64encode(x).decode()
    return {"v": 1, "wk": e(wk), "iv": e(iv), "ct": e(ct)}


def mode():
    """tools/mode.txt holds one word. "mirror" = publish the owner's full private view in the clear
    (the owner chose this on Nov 14 2026 while he is the only visitor). Anything else = public, scrubbed."""
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mode.txt")
    return open(f).read().strip().lower() if os.path.exists(f) else "public"


# Scott, Wed Dec 9 2026: share the app with friends. His old real-money bets (Robinhood/Kalshi, before Dec 6) and his
# real bankroll stay off the public site; they remain on the private dashboard and in his notes.
REAL_HEADER = ["added", "addedNote", "allTime", "allTimeUp", "bankroll", "bankrollTip", "change", "changeUp", "history",
               "myPicks", "start", "gaugeBest", "gaugeNow", "gaugeStart", "halveLine", "bestLabel", "starStep", "onVenue",
               "venue", "week", "weekUp"]
REAL_KEYS = re.compile(r"^(mine|bets|betsNet|betsStaked|betsTip|paid|paidC|stakeAmt)$")


def _drop(o, rx):
    if isinstance(o, dict):
        return {k: _drop(v, rx) for k, v in o.items() if not rx.match(k)}
    if isinstance(o, list):
        return [_drop(v, rx) for v in o]
    return o


def _clean_bet_text(o):
    if isinstance(o, dict):
        return {k: _clean_bet_text(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_clean_bet_text(v) for v in o]
    if isinstance(o, str):
        o = re.sub(r'<div class="form-row"><span class="form-who">Your bets</span>.*?</span><span class="form-sum">[^<]*</span></div>\n?', "", o, flags=re.S)
        o = re.sub(r"[;,]\s*your bets \d+–\d+, [+−-]\$[\d.,]+(\s*\(bankroll about \$[\d,]+\))?", "", o)
        o = re.sub(r"\s*Your bets went \d+–\d+, [+−-]\$[\d.,]+\.", "", o)
    return o


def no_real_money(snap):
    # Dec 24 (the 9:04 PM publish run held for this): ui/bank holds the real-money bankroll adjustment from Nov 27,
    # so it stays off the public site like the rest of the real bankroll (Scott's Dec 9 rule). Favorite teams and pins stay.
    if isinstance(snap.get("ui"), dict):
        snap["ui"].pop("bank", None)
    d = snap.get("dash", {})
    if "betsStrip" in d:
        d["betsStrip"] = {"bets": []}
    if "header" in d:
        h = unwrap(d["header"])
        d["header"] = {k: v for k, v in h.items() if k not in REAL_HEADER}
    for name in ("buyStrip", "recentPicks", "scorecard"):
        if name in d:
            d[name] = _drop(unwrap(d[name]), REAL_KEYS)
    # Dec 22: streak rows and trophy notes about Scott's old real bets stay off the public site too
    if "streaks" in d:
        st = unwrap(d["streaks"])
        if isinstance(st, dict) and isinstance(st.get("book"), list):
            st = dict(st)
            st["money"] = {"teams": []}  # Money Makers = his real bets by team
            st["book"] = [x for x in st["book"] if not re.search(r"robinhood|your bets", str(x.get("hint", "")) + " " + str(x.get("k", "")), re.I)]
            d["streaks"] = st
    if "clv" in d:
        cv = unwrap(d["clv"])
        if isinstance(cv, dict) and "bets" in cv:
            cv = dict(cv); cv["bets"] = {"items": []}; d["clv"] = cv
    for name in ("status", "report"):
        if name in d:
            d[name] = _clean_bet_text(unwrap(d[name]))
    if "trophies" in d:
        tr = unwrap(d["trophies"])
        if isinstance(tr, dict) and isinstance(tr.get("items"), list):
            tr = dict(tr)
            tr["items"] = [dict(x, tip=re.sub(r"\s*\(your \$[^)]*\)", "", str(x.get("tip", "")))) for x in tr["items"]]
            # First Cash is about a real-money bet: keep the trophy, drop the bet from its text (Scott OK Tue Dec 22 10:03 AM)
            tr["items"] = [dict(x, tip="Earned " + re.sub(r"^.*?Earned\s*", "", str(x.get("tip", ""))).split(" — ")[0].rstrip(".") + ".") if x.get("name") == "First Cash" and x.get("earned") else x for x in tr["items"]]
            d["trophies"] = tr


def folder_guard(src):
    """Dec 30: the 8:03 AM publish saved the Pick'em records (btm, ats_* names) into picks/, which wiped
    today's games and picks off the site. Refuse to build unless picks/ holds the per-sport records
    and dash/ looks complete, so a mixed-up folder never reaches the site."""
    names = [os.path.basename(f)[:-5] for f in glob.glob(os.path.join(src, "picks", "*.json"))]
    sports = {"cbb", "cfb", "nba", "nfl", "nhl", "soc", "mlb"}
    bad = [n for n in names if n not in sports and n != "today"]
    if bad or len(sports & set(names)) < 5:
        sys.exit("NOT WRITTEN: picks/ folder is wrong (expected the sport records cbb, cfb, nba, nfl, nhl, soc, mlb; got "
                 + ", ".join(sorted(names)[:6]) + (" ..." if len(names) > 6 else "") + "). Check that each collection went to its own folder.")
    dn = [os.path.basename(f)[:-5] for f in glob.glob(os.path.join(src, "dash", "*.json"))]
    if len(dn) < 20 or "header" not in dn:
        sys.exit("NOT WRITTEN: dash/ folder looks incomplete (" + str(len(dn)) + " records).")
    bn = [os.path.basename(f)[:-5] for f in glob.glob(os.path.join(src, "btm", "*.json"))]
    if any(n in sports for n in bn):
        sys.exit("NOT WRITTEN: btm/ folder holds sport pick records; the collections were mixed up.")


def fix_cards(snap):
    """Jan 1 2027 (Scott OK 6:43 PM; rulebook A230): check the runs' Top Pick cards before they reach the site and put
    right what the app would misread. A card with stars or from a formula is a real Top Pick: it never carries bet "$0"
    (the app reads "$0" as a fun pick) and it names its route. Prints one FIXED line per change."""
    bs = (snap.get("dash") or {}).get("buyStrip")
    if not isinstance(bs, dict):
        return snap
    for key in ("live", "recent"):
        for c in bs.get(key) or []:
            if not isinstance(c, dict) or c.get("fun") or c.get("lean"):
                continue
            real = (c.get("stars") or 0) >= 1 or c.get("formula") is True
            if not real:
                continue
            who = str(c.get("pick") or "")[:40]
            if str(c.get("bet") or "").strip() in ("", "$0") or str(c.get("bet") or "").startswith("$0 "):
                c["bet"] = "$%d" % int(c.get("paperStake") or 100)
                print("FIXED: %s card %s had bet $0; set to %s (A230)" % (key, who, c["bet"]))
            if not c.get("route"):
                for r in c.get("rules") or []:
                    if str(r).startswith(("cbb-v2", "cfb-open")):
                        c["route"] = str(r)
                        print("FIXED: %s card %s had no route; set to %s from its rules (A230)" % (key, who, c["route"]))
                        break
    return snap


def main(src, out):
    folder_guard(src)
    if mode() == "mirror":
        snap = full_snap(src)
        no_real_money(snap)
        fix_cards(snap)
        snap["mode"] = "full"
        snap["built"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        json.dump(snap, open(out, "w"), ensure_ascii=False, separators=(",", ":"))
        print("wrote", out, os.path.getsize(out), "bytes; MIRROR mode (owner's full view, not scrubbed);",
              len(snap["dash"]), "dash,", len(snap["picks"]), "picks,", len(snap["btm"]), "arena records")
        return
    snap = {"dash": {}, "picks": {}, "btm": {}}
    for name in DASH_ALLOW:
        f = os.path.join(src, "dash", name + ".json")
        if not os.path.exists(f):
            continue
        d = unwrap(json.load(open(f)))
        if name == "header":
            d = {k: d[k] for k in HEADER_KEEP if k in d}
        snap["dash"][name] = blank_private_strings(scrub(d))
    snap["dash"]["betsStrip"] = {"bets": []}
    for f in sorted(glob.glob(os.path.join(src, "picks", "*.json"))):
        name = os.path.basename(f)[:-5]
        if name == "today":
            continue
        snap["picks"][name] = blank_private_strings(scrub(unwrap(json.load(open(f)))))
    left = private_hits(snap)  # checked BEFORE the encrypted owner view is attached
    if left:
        sys.exit("NOT WRITTEN: private-looking text still present at: " + ", ".join(left[:10]))
    # v1480 (fresh-eyes review, Dec 29): the runs' "(test)" source labels in a pick's line never reach the public site
    for pr in snap["picks"].values():
        for r in (pr.get("rows") or []) if isinstance(pr, dict) else []:
            if isinstance(r, dict) and isinstance(r.get("tierTip"), str):
                r["tierTip"] = r["tierTip"].replace(" (test)", "")
    fix_cards(snap)
    snap["built"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    note = ""
    keys = os.path.join(os.path.dirname(os.path.abspath(out)), "keys.json")
    if os.path.exists(keys):
        try:
            snap["locked"] = lock(fix_cards(full_snap(src)), json.load(open(keys)))
            note = " + locked owner view"
        except Exception as e:  # never block the public update
            note = " (owner view skipped: %s)" % type(e).__name__
    json.dump(snap, open(out, "w"), ensure_ascii=False, separators=(",", ":"))
    print("wrote", out, os.path.getsize(out), "bytes;", len(snap["dash"]), "dash records,", len(snap["picks"]), "pick records" + note)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
