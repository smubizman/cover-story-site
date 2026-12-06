"""Season record catch-up for Cover Story (dash/apSummary).

Usage: python3 -I ap_recount.py <apSummary.json> <data.json or picks dir> <out.json> [--since YYYY-MM-DD]

Adds every graded pick row from the days after the summary's `thruDate` (Central time)
through yesterday to the All Our Picks totals, then sets `thruDate` to yesterday.
Today's games are left for tomorrow's run, so a day is only ever counted once.
Counts: chip W / "½ W" -> win, L / "½ L" -> loss, P / Push -> push; EVEN, Pending and blanks are
not counted (EVEN = a no-pick row shown only). Picked the winner from "picked winner ✓/✗" in the sub.
Dollars for NHL and soccer come from "(+$x" / "(−$x" in the sub.
Prints one summary line. Added Sun Dec 6 2026 (Scott OK) after the recount was dropped for time twice.
"""
import json, os, re, sys, datetime as dt
from zoneinfo import ZoneInfo

CT = ZoneInfo("America/Chicago")
DASH = "–"
LAB = {"nfl": "NFL", "cfb": "CFB", "nba": "NBA", "nhl": "NHL", "soc": "Soccer", "mlb": "MLB", "cbb": "CBB"}


def unwrap(x):
    if isinstance(x, dict) and "json" in x:
        j = x["json"]
        return json.loads(j) if isinstance(j, str) else j
    return x


def rows_from(path):
    out = {}
    if os.path.isdir(path):
        for f in os.listdir(path):
            if f.endswith(".json"):
                sp = f.split("__")[-1][:-5]
                r = unwrap(json.load(open(os.path.join(path, f))))
                out[sp] = r.get("rows", r) if isinstance(r, dict) else r
    else:
        d = json.load(open(path))
        for sp, v in d.get("picks", {}).items():
            r = unwrap(v)
            out[sp] = r.get("rows", r) if isinstance(r, dict) else r
    return out


def ctday(s):
    try:
        return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone(CT).date()
    except Exception:
        return None


def rec(s):
    m = re.search(r"(\d+)\s*[–-]\s*(\d+)(?:\s*[–-]\s*(\d+))?", s or "")
    return [int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)] if m else None


def fmt(w, l, p, keep_p=True):
    return f"{w}{DASH}{l}" + (f"{DASH}{p}" if (p or keep_p) else "")


def money(s):
    m = re.search(r"≈?([−-])?\$([\d.]+)", s or "")
    return (-1 if m and m.group(1) else 1) * float(m.group(2)) if m else None


def main():
    a_path, p_path, out = sys.argv[1:4]
    since = None
    if "--since" in sys.argv:
        since = dt.date.fromisoformat(sys.argv[sys.argv.index("--since") + 1])
    raw = json.load(open(a_path))
    S = unwrap(raw)
    thru = dt.date.fromisoformat(S["thruDate"]) if S.get("thruDate") else None
    start = since or (thru + dt.timedelta(days=1) if thru else None)
    if not start:
        sys.exit("no thruDate in the summary; pass --since YYYY-MM-DD the first time")
    today = dt.datetime.now(CT).date()
    last = today - dt.timedelta(days=1)
    if start > last:
        print("apSummary: nothing to add (thru %s)" % (thru or last))
        return
    R = rows_from(p_path)
    tot = {"w": 0, "l": 0, "p": 0, "sw": 0, "sl": 0}
    per = {}
    for sp, rows in R.items():
        for r in rows or []:
            d = ctday(r.get("start"))
            if not d or d < start or d > last:
                continue
            res = r.get("result") or {}
            chip = str(res.get("chip") or "").replace("½", "").strip()
            sub = str(res.get("sub") or "")
            k = "w" if chip == "W" else "l" if chip == "L" else "p" if chip in ("P", "Push") else None
            if not k:
                continue
            q = per.setdefault(sp, {"w": 0, "l": 0, "p": 0, "usd": 0.0})
            q[k] += 1
            tot[k] += 1
            mm = re.search(r"\(([+−-])\$([\d.]+)", sub)
            if mm:
                q["usd"] += (-1 if mm.group(1) in "−-" else 1) * float(mm.group(2))
            if "picked winner ✓" in sub:
                tot["sw"] += 1
            elif "picked winner ✗" in sub:
                tot["sl"] += 1
    w, l, p = rec(S.get("atsAll"))
    S["atsAll"] = fmt(w + tot["w"], l + tot["l"], p + tot["p"])
    n = w + tot["w"] + l + tot["l"] + p + tot["p"]
    lastname = last.strftime("%a")
    S["atsNote"] = f"{n} games · thru {lastname} night games"
    if S.get("suAll"):
        sw, sl, _ = rec(S["suAll"])
        S["suAll"] = f"{sw + tot['sw']}{DASH}{sl + tot['sl']}"
        S["suNote"] = f"{sw + tot['sw'] + sl + tot['sl']} games · thru {lastname} night games"
    for b in S.get("bySport", []):
        sp = next((k for k, v in LAB.items() if v == b.get("label")), None)
        q = per.get(sp)
        if not q:
            continue
        txt = b.get("rec", "")
        if sp in ("nhl", "soc"):
            # first money figure and first W–L(–P) are the current rule's
            m0 = money(txt)
            if m0 is not None:
                nv = m0 + q["usd"]
                txt = re.sub(r"≈?[−-]?\$[\d.]+", ("≈" + ("−" if nv < 0 else "+") + "$%.2f" % abs(nv)).replace("$", "\\$"), txt, count=1).replace("\\$", "$")
            r0 = rec(txt)
            if r0:
                has_p = bool(re.search(r"\d+\s*[–-]\s*\d+\s*[–-]\s*\d+", txt))
                newr = fmt(r0[0] + q["w"], r0[1] + q["l"], r0[2] + q["p"], keep_p=has_p)
                txt = re.sub(r"\d+\s*[–-]\s*\d+(?:\s*[–-]\s*\d+)?", newr, txt, count=1)
            txt = txt.replace("(thru Fri)", "(thru %s)" % lastname)
        else:
            r0 = rec(txt)
            if r0:
                txt = fmt(r0[0] + q["w"], r0[1] + q["l"], r0[2] + q["p"])
        b["rec"] = txt
    S["thruDate"] = last.isoformat()
    json.dump(S, open(out, "w"), ensure_ascii=False)
    print("apSummary: added %s to %s: %d–%d–%d (%s); now %s, thru %s" % (
        start, last, tot["w"], tot["l"], tot["p"],
        ", ".join("%s %d–%d–%d" % (k, v["w"], v["l"], v["p"]) for k, v in sorted(per.items())),
        S["atsAll"], S["thruDate"]))


if __name__ == "__main__":
    main()
