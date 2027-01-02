#!/usr/bin/env bash
# Before-and-after check for Cover Story. Runs every check on the old site and on the new one
# (both with the NEW data, so only the code differs) and lists anything that worked before
# and is broken now. Exit 1 if anything got worse.
# Usage: bash tools/compare.sh <before_dir> <after_dir> [report_file]
# Added Sun Dec 6 2026 (Scott OK). Run it before every push of app.js, app.css or index.html.
set -u
B=$(cd "$1" && pwd); A=$(cd "$2" && pwd); OUT=${3:-/tmp/cs-compare.txt}
T=$(cd "$(dirname "$0")" && pwd)          # use the NEW checks on both sides
cp "$A/data.json" "$B/data.json"
[ -f "$A/live.json" ] && cp "$A/live.json" "$B/live.json"
W=$(mktemp -d)
run () { # $1 dir  $2 tag
  node "$T/guard.js" "$1" "$T/dont_break.json" > "$W/$2.guard" 2>&1
  node "$T/tab_sweep.js" "$1" phone > "$W/$2.sweep" 2>&1
  node "$T/tab_sweep.js" "$1" desk >> "$W/$2.sweep" 2>&1
  if [ "${QUICK:-0}" != 1 ]; then node "$T/phone_check.js" "$1" "iPhone 13" > "$W/$2.phone" 2>&1; else : > "$W/$2.phone"; fi
}
run "$B" before & run "$A" after &
wait
# practice day (Scott OK Fri Dec 25 2026): the same recorded day every time, on 5 screen sizes; the new site must be fully clean.
# Jan 1 2027: it runs after the two sweeps instead of beside them; with all three at once the machine got so busy that pages
# missed the check's time limits ("did not load", pop-up not redrawn in 0.5 s) on old and new versions alike.
node "$T/practice_day.js" "$A" > "$W/after.pday" 2>&1
# Jan 1 2027 (Scott OK 6:43 PM): a second recorded day (tools/practice/day2: CFP games and bowls with labels, a finished Top Pick,
# live games, breaking news) on an upright and a sideways phone
[ -d "$T/practice/day2" ] && PDAY=day2 node "$T/practice_day.js" "$A" quick 2>&1 | sed 's/^PROBLEM /PROBLEM day 2 · /' >> "$W/after.pday"
norm () { sed -E 's/[0-9]+(\.[0-9]+)?/#/g' "$1" | sort -u; }
{
  echo "Cover Story before/after check $(date '+%a %b %-d %-I:%M %p %Z')"
  echo
  NEW_MISSING=$(comm -13 <(grep '^MISSING' "$W/before.guard" | sed -E 's/  \(.*//' | sort -u) <(grep '^MISSING' "$W/after.guard" | sed -E 's/  \(.*//' | sort -u))
  NEW_SWEEP=$(comm -13 <(grep '^PROBLEM' "$W/before.sweep" | norm /dev/stdin) <(grep '^PROBLEM' "$W/after.sweep" | norm /dev/stdin))
  extract () { tr '\n' '\x01' < "$1" | sed -E 's/.*problems: //; s/\| errors:.*//' | tr '\x01' '\n' | sed 's/^ *//' | grep -v '^none' | grep -v '^$'; }
  NEW_PHONE=$(comm -13 <(extract "$W/before.phone" | norm /dev/stdin) <(extract "$W/after.phone" | norm /dev/stdin))
  ERR_B=$(grep -o 'errors: .*' "$W/before.phone" "$W/before.guard" 2>/dev/null | sed 's/.*errors: //' | sort -u)
  ERR_A=$(grep -o 'errors: .*' "$W/after.phone" "$W/after.guard" 2>/dev/null | sed 's/.*errors: //' | sort -u)
  NEW_ERR=$(comm -13 <(echo "$ERR_B" | grep -v '^none$') <(echo "$ERR_A" | grep -v '^none$'))
  PDAY=$(grep '^PROBLEM' "$W/after.pday" | sed 's/^PROBLEM //' | sort -u)
  # on GitHub's own run the practice day is shown but never puts files back (a slow runner must not undo a good push); the push from the chat is the gate
  PDAYG=""; if [ "${GITHUB_ACTIONS:-}" = true ] && [ -n "$PDAY" ]; then PDAYG="$PDAY"; PDAY=""; fi
  CANT=$(grep -h -E 'could not run|^guard could not' "$W"/after.* || true)
  STAMP=$(cd "$A" && python3 -I -c "import hashlib;print(hashlib.md5(open('app.js','rb').read()+open('app.css','rb').read()).hexdigest()[:8])")
  N=$(grep -o "$STAMP" "$A/index.html" | wc -l); grep -q "\"$STAMP\"" "$A/version.json" || N=0
  [ "$N" -ge 3 ] || CANT="$CANT${CANT:+
}version stamp out of step: index.html/version.json should say $STAMP (phones would not get the new version)"
  echo "Don't-break list (after): $(tail -1 "$W/after.guard")"
  echo "Practice day (after): $(tail -1 "$W/after.pday")"
  [ -n "$NEW_MISSING" ] && { echo; echo "WORKED BEFORE, MISSING NOW:"; echo "$NEW_MISSING" | sed 's/^MISSING */  - /'; }
  [ -n "$NEW_SWEEP" ]   && { echo; echo "NEW PROBLEMS ON THE TAB SWEEP:"; echo "$NEW_SWEEP" | sed 's/^/  - /'; }
  [ -n "$NEW_PHONE" ]   && { echo; echo "NEW PROBLEMS ON THE PHONE CHECK:"; echo "$NEW_PHONE" | sed 's/^/  - /'; }
  [ -n "$PDAY" ]        && { echo; echo "PRACTICE DAY PROBLEMS (must be none):"; echo "$PDAY" | head -40 | sed 's/^/  - /'; }
  [ -n "$PDAYG" ]       && { echo; echo "PRACTICE DAY (report only on GitHub):"; echo "$PDAYG" | head -40 | sed 's/^/  - /'; }
  [ -n "$NEW_ERR" ]     && { echo; echo "NEW SCRIPT ERRORS:"; echo "$NEW_ERR" | sed 's/^/  - /'; }
  [ -n "$CANT" ]        && { echo; echo "A CHECK COULD NOT RUN ON THE NEW SITE:"; echo "$CANT" | sed 's/^/  - /'; }
  if [ -z "$NEW_MISSING$NEW_SWEEP$NEW_PHONE$NEW_ERR$CANT$PDAY" ]; then echo; echo "RESULT: nothing got worse"; else echo; echo "RESULT: something got worse"; fi
} | tee "$OUT"
grep -q 'RESULT: nothing got worse' "$OUT"
