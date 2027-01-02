# Cover Story site: rules for every chat

This repo IS The Cover Story app: https://smubizman.github.io/cover-story-site/ (Scott's home-screen icon).
The Claude dashboard artifact is only a place to try ideas. Scott decided on Sun Dec 6 2026 that this site is the one that counts.

## Don't break what already works
1. Before pushing any change to app.js, app.css or index.html, run the before-and-after check:
   `git worktree add /tmp/before HEAD && bash tools/compare.sh /tmp/before . && git worktree remove --force /tmp/before`
   It must end with "RESULT: nothing got worse". If it doesn't, fix it before pushing.
   It includes the practice day (tools/practice_day.js, Scott OK Dec 25 2026): one recorded day with the tricky cases (bowl games in Last night, a pick written with the full team name, unposted picks, 13 open bets) on an upright phone, two sideways phones and two computer widths. The new version must show no practice-day problems at all. When a new kind of break gets past it, add a check for it there. Re-record the day (node tools/practice/record.js .) only on purpose.
1b. Fresh-eyes review before any visual change (Scott, Tue Dec 29 2026 9:27-9:28 AM: "maybe one of the checks needs to be do the screens make sense and do they work good?" / "And do they look good?"): run `node tools/practice/screens.js . /tmp/screens`, then have a separate reviewer (an agent that did not build the change) read every screenshot and report repeats, confusing or contradictory text, anything broken-looking, and anything dull or cluttered. Fix what it finds before pushing. The practice day also runs a repeat detector (tools/practice/repeat_check.js) and an early-morning pass (tools/practice/early, 5:15 AM before the first update).
1c. Live audit before any change that touches grading, bets, Pick'em or results, and every morning in the daily app check (Scott, Tue Dec 29 2026 10:41-10:44 AM): `node tools/live_audit.js .` opens the site with today's real scores and Scott's own saved bets and Pick'em picks (read-only), re-grades every graded item from the final score and its own line, runs the repeat detector on every tab and chip, and opens every upcoming game. It must end "live audit done: 0 problems".
2. Keep the version stamp in step: index.html (3 places) and version.json use the first 8 hex of md5(app.js + app.css). tools/compare.sh checks this.
3. When Scott approves a new feature or fix, add one line for it to tools/dont_break.json in the same push.
4. Bringing a change over from the dashboard artifact: copy only that change. Never paste the whole artifact over app.js; that is how earlier fixes were lost.
5. GitHub runs the same check on every app push (.github/workflows/guard.yml). If something that worked got broken, it puts the app files back and opens an issue.
6. More than one chat may be working on this site at once. Always fetch and rebase on origin/main right before pushing, and use the next free v-number.
7. Last version Scott confirmed working: branch known-good-2026-12-06.

## Only one chat changes the app (Scott OK, Sun Dec 6 2026, 12:46 PM; rulebook A181)
8. Only Scott's pinned main Cover Story chat changes app.js, app.css, index.html, the rulebook or scheduled tasks. A chat that started from a scheduled run or a run's notification never does. If Scott asks for a change there, say: "Please bring this to your pinned Cover Story chat so only one chat changes the app."

## Fixes-only week (Scott OK Fri Jan 1 2027, 6:43 PM: "Let's go with all of your picks here")
9. Through Fri Jan 8 2027: no new features, only fixes and the cleanup below. At most one app update (app.js, app.css, index.html) a day, batched, with every check (before-and-after, fresh-eyes review, live audit).
10. The cleanup: fold stacked wrappers and override rules back into single pieces and remove dead code, one area per update, with the before-and-after check on each step.
11. The hourly publish step (tools/make_data.py fix_cards) corrects Top Pick cards the app would misread (bet "$0", missing route; rulebook A230) and prints a FIXED line; tools/data_check.py flags any that get through.
12. The before-and-after check runs two recorded days: tools/practice/day (Dec 25) and tools/practice/day2 (Jan 1 evening: CFP games with labels, a finished Top Pick, live games, breaking news).
