# Cover Story site: rules for every chat

This repo IS The Cover Story app: https://smubizman.github.io/cover-story-site/ (Scott's home-screen icon).
The Claude dashboard artifact is only a place to try ideas. Scott decided on Sun Dec 6 2026 that this site is the one that counts.

## Don't break what already works
1. Before pushing any change to app.js, app.css or index.html, run the before-and-after check:
   `git worktree add /tmp/before HEAD && bash tools/compare.sh /tmp/before . && git worktree remove --force /tmp/before`
   It must end with "RESULT: nothing got worse". If it doesn't, fix it before pushing.
2. Keep the version hash in index.html in step: it is the first 8 hex of sha1(app.js + app.css).
3. When Scott approves a new feature or fix, add one line for it to tools/dont_break.json in the same push.
4. Bringing a change over from the dashboard artifact: copy only that change. Never paste the whole artifact over app.js; that is how earlier fixes were lost.
5. GitHub runs the same check on every app push (.github/workflows/guard.yml). If something that worked got broken, it puts the app files back and opens an issue.
6. Last version Scott confirmed working: branch known-good-2026-12-06.
