"""Phone alerts sender for Cover Story (v1472, Scott OK Mon Dec 28 2026 9:48 AM).

Usage: python3 tools/push_send.py <live.json> <state.json>
Runs inside the live-scores job after each live.json refresh. Needs the PUSH_KEYS secret
(JSON {"vapid": PEM, "rsa": PEM}, made by push-setup.html); without it, it does nothing.

Reads, with the site's public publishable key only:
  cs_picks rows k=push      -> each phone's locked alert address (opened with the rsa key)
  cs_picks rows ls:cs-pa-v1 / ls:cs-daily-v1 for those players -> their open bets and daily pick
Sends: a bet or daily pick that went final (graded here from the final score and the bet's own
line, like the app), and Today's Top Picks when the published data.json shows new ones.
state.json remembers what was sent so nothing is sent twice. Never prints keys or addresses.
"""
import base64, datetime as dt, hashlib, json, os, re, sys, tempfile, urllib.request

SB = "https://hfhjarvjlfuecpkoikwo.supabase.co/rest/v1/cs_picks"
SITE = "https://smubizman.github.io/cover-story-site/"
KEY = "sb_publishable_0qCLtTte8j52MK4_6yKYEw_Wpo9-qCx"
NOW = dt.datetime.now(dt.timezone.utc)
try:
    from zoneinfo import ZoneInfo
    CT = ZoneInfo("America/Chicago")
except Exception:  # pragma: no cover
    CT = dt.timezone(dt.timedelta(hours=-6))


def enz(x):
    return re.sub(r"[^a-z0-9]", "", str(x or "").lower())


def h8(s):
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def get_json(url, headers=None):
    req = urllib.request.Request(url, headers=dict({"User-Agent": "cover-story-push"}, **(headers or {})))
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.load(r)


def sb(q):
    return get_json(SB + "?" + q, {"apikey": KEY})


def parse_iso(s):
    try:
        return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except Exception:
        return None


def unlock(blob, rsa_key):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    k = rsa_key.decrypt(base64.b64decode(blob["k"]), padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None))
    return json.loads(AESGCM(k).decrypt(base64.b64decode(blob["iv"]), base64.b64decode(blob["c"]), None))


# ---------- grading (same idea as the app's csBetInfo) ----------
def comp_names(c):
    t = c.get("team") or {}
    return [str(v).lower() for v in (t.get("displayName"), t.get("shortDisplayName"), t.get("location"), t.get("name"), t.get("abbreviation")) if v]


def find_event(boards, sp, a, h, st):
    t0 = parse_iso(st)
    for ev in (boards.get(sp) or {}).get("events", []):
        cs = ((ev.get("competitions") or [{}])[0]).get("competitors", [])
        aw = next((c for c in cs if c.get("homeAway") == "away"), None)
        hm = next((c for c in cs if c.get("homeAway") == "home"), None)
        if not aw or not hm:
            continue
        if enz(a) in {enz(n) for n in comp_names(aw)} and enz(h) in {enz(n) for n in comp_names(hm)}:
            te = parse_iso(ev.get("date"))
            if t0 and te and abs((te - t0).total_seconds()) > 6 * 3600:
                continue
            return ev, aw, hm
    return None


def grade(boards, sp, a, h, st, lab):
    f = find_event(boards, sp, a, h, st)
    if not f:
        return None
    ev, aw, hm = f
    ty = ((ev.get("status") or {}).get("type") or {})
    if not (ty.get("completed") or ty.get("state") == "post"):
        return None
    try:
        sa, sh = float(aw.get("score")), float(hm.get("score"))
    except Exception:
        return None
    L = re.sub(r"^★\s*", "", str(lab or "")).strip()
    lw = L.lower()
    side, best = None, 0
    for sd, names in (("a", [a.lower()] + comp_names(aw)), ("h", [h.lower()] + comp_names(hm))):
        for n in names:
            if n and lw.startswith(n) and len(n) > best:
                best, side = len(n), sd
    if not side:
        return None
    m = re.search(r"([+\-−])\s?(\d+(?:\.\d+)?)\s*(?:\(.*\))?$", L)
    num = 0.0 if re.search(r"\bPK\b", L, re.I) else ((1 if m.group(1) == "+" else -1) * float(m.group(2)) if m else None)
    if re.search(r"\b(wins|ML|to win)\b", L, re.I):
        num = None
    mg = sh - sa if side == "h" else sa - sh
    cov = mg if num is None else round(mg + num, 1)
    r = "W" if cov > 0 else "L" if cov < 0 else "P"
    an = (aw.get("team") or {}).get("abbreviation") or a
    hn = (hm.get("team") or {}).get("abbreviation") or h
    return {"r": r, "score": "%s %d, %s %d" % (an, sa, hn, sh)}


def money(x):
    return ("+" if x > 0 else "−" if x < 0 else "") + "$" + format(abs(round(x)), ",")


def main():
    live_path, state_path = sys.argv[1], sys.argv[2]
    raw = os.environ.get("PUSH_KEYS", "").strip()
    if not raw:
        print("push: no PUSH_KEYS secret yet, nothing sent")
        return
    from cryptography.hazmat.primitives import serialization
    from pywebpush import webpush, WebPushException
    keys = json.loads(raw)
    rsa_key = serialization.load_pem_private_key(keys["rsa"].encode(), password=None)
    vf = tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False)
    vf.write(keys["vapid"]); vf.close()
    try:
        state = json.load(open(state_path))
    except Exception:
        state = {}
    sent, dead, top = state.setdefault("sent", {}), state.setdefault("dead", {}), state.setdefault("top", {})
    boards = (json.load(open(live_path)) or {}).get("boards", {})

    subs = {}
    for r in sb("select=user_id,v,updated_at&k=eq.push&limit=5000"):
        v = r.get("v") or {}
        if v.get("off") or not isinstance(v.get("e"), dict):
            continue
        try:
            o = unlock(v["e"], rsa_key)
        except Exception:
            continue
        sub = o.get("sub") or {}
        if not sub.get("endpoint") or h8(sub["endpoint"]) in dead:
            continue
        subs[r["user_id"]] = {"sub": sub, "p": o.get("p") or {"s": 1, "d": 1, "t": 1}}
    if not subs:
        print("push: 0 phones")
        return

    def blobs(k):
        out = {}
        for r in sb("select=user_id,v&k=eq.ls:%s&limit=5000" % k):
            if r.get("user_id") in subs:
                try:
                    out[r["user_id"]] = json.loads((r.get("v") or {}).get("s") or "{}")
                except Exception:
                    pass
        return out
    pa, dl = blobs("cs-pa-v1"), blobs("cs-daily-v1")

    # Today's Top Picks (published data.json)
    top_msg = None
    try:
        d = get_json(SITE + "data.json?t=%d" % int(NOW.timestamp()))
        td = ((d.get("dash") or {}).get("buyStrip") or {}).get("today") or {}
        day = NOW.astimezone(CT).strftime("%Y-%m-%d")
        n = int(td.get("posted") or 0)
        if td.get("date") == day and n > int(top.get(day, 0)):
            more = int(top.get(day, 0))
            top_msg = ("%d more Top Pick%s just posted" % (n - more, "" if n - more == 1 else "s")) if more else ("Today's Top Picks are in: %d posted" % n)
            top = {day: n}
            state["top"] = top
    except Exception as e:
        print("push: data.json read failed", type(e).__name__)

    cutoff = NOW - dt.timedelta(hours=36)
    out = []
    for u, s in subs.items():
        msgs = []
        if s["p"].get("s", 1):
            b = pa.get(u) or {}
            gone = set((b.get("x") or {}).keys())
            for bid, x in (b.get("b") or {}).items():
                if not isinstance(x, dict) or x.get("r") or bid in gone:
                    continue
                k = h8(u + "|" + bid)
                t = parse_iso(x.get("st"))
                if k in sent or not t or t < cutoff or t > NOW:
                    continue
                q = bid.split("|")
                if len(q) < 4:
                    continue
                g = grade(boards, q[0], q[1], q[2], x.get("st"), x.get("lab"))
                if not g:
                    continue
                amt = float(x.get("amt") or 0)
                pl = amt * 100 / 110 if g["r"] == "W" else -amt if g["r"] == "L" else 0
                word = {"W": "✅ Won", "L": "❌ Lost", "P": "➖ Push"}[g["r"]]
                msgs.append((k, "%s: %s" % (word, x.get("lab")), "%s · %s" % (g["score"], money(pl) if pl else "money back"), "./"))
        if s["p"].get("d", 1):
            for day, x in ((dl.get(u) or {}).get("d") or {}).items():
                if not isinstance(x, dict) or x.get("r") or not x.get("lab"):
                    continue
                k = h8(u + "|daily|" + day)
                t = parse_iso(x.get("st"))
                if k in sent or not t or t < cutoff or t > NOW:
                    continue
                g = grade(boards, x.get("sp"), x.get("a"), x.get("h"), x.get("st"), x.get("lab"))
                if g:
                    word = {"W": "✅ right", "L": "❌ missed", "P": "➖ a push"}[g["r"]]
                    msgs.append((k, "Daily pick: %s" % word, "%s · %s" % (x.get("lab"), g["score"]), "./"))
        if top_msg and s["p"].get("t", 1):
            msgs.append(("top|" + "-".join(state["top"].keys()), "Cover Story", top_msg + ". For entertainment only.", "./"))
        if len(msgs) > 3:
            w = sum(1 for m in msgs if m[1].startswith("✅"))
            l = sum(1 for m in msgs if m[1].startswith("❌"))
            msgs = [(None, "%d results are in" % len(msgs), "%d won, %d lost. Open My Bets for the details." % (w, l), "./", [m[0] for m in msgs])]
        for m in msgs:
            out.append((u, s["sub"], m))

    ok = bad = 0
    for u, sub, m in out:
        body = json.dumps({"title": m[1], "body": m[2], "url": m[3], "tag": (m[0] or "batch")[:32]})
        try:
            webpush(subscription_info=sub, data=body, vapid_private_key=vf.name,
                    vapid_claims={"sub": "mailto:shensley@smu.edu"}, ttl=6 * 3600)
            ok += 1
        except WebPushException as e:
            code = getattr(getattr(e, "response", None), "status_code", 0)
            if code in (404, 410):
                dead[h8(sub["endpoint"])] = NOW.strftime("%Y-%m-%d")
            bad += 1
        except Exception:
            bad += 1
        for k in (m[4] if len(m) > 4 else [m[0]]):
            if k and not k.startswith("top|"):
                sent[k] = NOW.strftime("%Y-%m-%d")
    # keep the memory small: forget sends older than 5 days
    old = (NOW - dt.timedelta(days=5)).strftime("%Y-%m-%d")
    state["sent"] = {k: v for k, v in sent.items() if v >= old}
    os.unlink(vf.name)
    json.dump(state, open(state_path, "w"), sort_keys=True)
    print("push: %d phones, %d sent, %d failed" % (len(subs), ok, bad))


if __name__ == "__main__":
    main()
