# Cover Story: current state (read this first in any new chat)

Updated Wed Dec 23 2026, 9:40 AM CT, by Scott's pinned Cover Story chat.

## Who changes what
- Only Scott's pinned Cover Story chat changes the website code (app.js, app.css, index.html), the rulebook (dashboard record code/addenda), betting rules and scheduled tasks (rule A181).
- Any other chat (Claude Duet, a run's own chat, a side chat) can read, review and suggest, but never pushes to the GitHub repo. When it finds something, Scott brings it to the pinned chat, which makes the change.
- Chats can't talk to each other live. They share only what is saved: the rulebook, the Project files, memory notes and the GitHub repo (which keeps a copy of this note as CURRENT_STATE.md).
- Shared memory notes can lag behind. When they disagree with this file or the rulebook, this file and the rulebook win.

## Latest versions
- Website: v1444 (Dec 24). Site: https://smubizman.github.io/cover-story-site/
  - v1399: the Dec 21 look is the normal look (flat team chips, scoreboard pick cards with team-color wash, 'Our side' and 'Line' labels, sentence case, Scores three across on computers, streak and badge chips). ?look=now brings back the old look on one browser.
  - v1400: Today's games grouped by sport, one header per sport with a faint ball in the background; sport marks use the original ball pictures.
  - v1401: tap any game to make a Play Along pick on either side (our side marked); a bankroll pill next to the gear on every screen opens My bets (open Play Along and Pick'em bets, bankroll trend since Nov 28).
  - v1402–v1404: bankroll pill shows in every look and sits just left of the gear; search, gear and pill moved down a bit on phones.
  - v1405–v1407: NFL playoffs + Super Bowl bracket (projected field until Week 18, picks lock at the first Wild Card kickoff; model is a point-margin rating until the field is set, then our NFL ratings + betting lines) and one Brackets spot in Game Room (CFP, NFL, March Madness, chip per event). On for everyone Dec 21.
  - v1444 (Dec 24, Scott 12:03 AM: Broncos didn't move forward): the NFL bracket was right (the NFL reseeds; the 2 seed can never play the 1 seed in the Divisional round, and Divisional games appear only after all 3 Wild Card picks). Now a note above the bracket names the teams moving on and how many Wild Card picks are left, and empty Divisional slots say 'N more picks to fill'.
  - v1443 (Dec 23, Scott 9:34 PM): Game Room's CFP, NFL and March Madness chips are hidden (they duplicated the Brackets chip); open them from Brackets, which stays lit while one is showing. The chapters still exist, so links and tiles to them work; tools/guard.js and tools/tab_sweep.js reach hidden chips by clicking them in the page.
  - v1442 (Dec 23, Scott OK 8:58 PM, Visual Refresh board 'Glossy look'): the logo's shine on tap-and-win pieces (active tab, Ride CS, Make today's picks, selected chip, CS tag, bankroll pill, gear, search, streak chip, earned badges as gold medals, team chips with a top shine); scores, names and pick text stay flat. News sport chips: the sat-out row follows the chip and an empty sport says so (Golf showed only the sat-out row). No red dot on the News tab (Scott 9:02 PM).
  - v1441 (Dec 23, Scott 8:27 PM screenshots): sideways phone (short, wide screen) live score cards put the clock under the scores on narrow cards, so scores never sit on names; search, gear and bankroll pill move left of a side status strip.
  - v1440 (Dec 23, Scott: sideways iPhone Duo still broken): closed the gap where a width between 899 and 900px got neither the phone nor the computer layout (phone rules now max-width:899.98px); live score cards give the scores the room they need and let names wrap, with smaller scores on narrow cards, so scores never sit on names; computer layout keeps clear of a sideways phone's side status strips.
  - v1439 (Dec 23, Scott 5:47 PM): settled Pick'em rows show the final score (also when the game left the board) and covered/missed by how much; phone tab bar correction now measures where the bar really is and only moves it so its bottom meets the visible bottom (v1438 pushed it off screen on the opened iPhone Duo); page footer shows the screen sizes the phone reports.
  - v1438 (Dec 23, Scott OK 4:58 PM and 5:13 PM): full-color tab icons (CS shield, green ticket, red scoreboard, gold trophy, blue newspaper); My Bets chips Open, This week, Results, My stats; fantasy weekly shows "You vs Cover Story" points under your lineup and opens Cover Story's lineup (still hidden until you add a player); phone tab bar stops at the app edge beside a side system bar and follows the real bottom of the visible screen (iPhone Duo folded and opened).
  - v1437 (Dec 23, Scott OK 4:38 PM, option A): favorite-team games get a faded wash in that team's color, a thin gold edge and the gold pennant by the name (Today rows); Scores cards say "Your team" in the header; bottom tab renamed Home (Today stays as the first chip).
  - v1436 (Dec 23, Scott OK 3:35 PM "go on all of them"): CFP late entry (pick games that have not started; each quarterfinal locks at its ESPN kickoff; picks made before the first kickoff stay locked); CFP results also fill from ESPN finals (Texas 44, Boise State 18 was missing); first-open tour explains Ride CS and Fade CS and play money; a new player sees "Cover Story is down $X since Nov 28. Your turn." instead of "You lead"; owner code behind an "Owner sign-in" link; Every pick finals show the score big; the backup live-score job (live-scores.yml) starts its next run itself 9 AM to 1 AM Central.
  - v1435 (Dec 23, new-user walkthrough): Follow on Scores fixed (a local "var gk" hid gk() in the tap handler); Game Room badge chip counts only earned badges; Today scoreboard and My Bets race show money riding on open bets; ★ no longer deleted mid-text ("(★★★ Pick)", By Stars, no glued "$10,000on"); "No Top Picks today" wording; Escape closes the bet sheet; started-game pop-up says picks are closed; live cards on Scores give names more room.
  - v1434 (Dec 23): phone tab buttons spread across the whole bar (side safe-area padding was squeezing them left on Scott's phone).
  - v1433 (Dec 23): on phones the tab bar sits flush on the bottom edge (solid behind the home bar, rounded top corners) instead of floating with page showing underneath.
  - v1432 (Dec 23, Scott OK 11:17 AM): tab bar is a floating dock (raised panel, soft shadow) with a lit gold button for the current tab that presses down on tap, phone and computer, dark and light; Game Room chip "Bracket" renamed "March Madness" (code still keys on "Bracket").
  - v1431 (Dec 23): brackets (NFL, CFP, March Madness) keep their sideways scroll after each pick on phones (picking a Divisional game no longer jumps back to Wild Card); NFL key shows the real Cover Story pick marker and says to swipe for later rounds.
  - v1430 (Dec 23): on phones the Today tab row sits below the bankroll pill, gear and search, at the top and while scrolling.
  - v1429 (Dec 23, Scott OK 9:37 AM): the Picks page is folded into Today. Today's chips: Today, Picks, Record, Every Pick. Every link that used to open Picks (All picks, Cover Story's picks on My Bets, Record links) now opens Today on that chapter. Bottom bar stays Today, My Bets, Scores, Game Room, News.
  - v1428 (Dec 23, option A step 3 of 3, Scott OK 9:15 AM): My Bets adds the weekly race vs Cover Story (resets Monday; your W-L and $ vs Cover Story's Top Picks), a last-night line, a count of Beat the Model weeks, and Friends vs the model (Pick'em picks this week, people you follow or everyone, ranked by $ ahead of Cover Story on the same games). Today's "who leads the week" now uses dollars. Option A is complete.
  - v1427 (Dec 23, option A step 2 of 3, Scott OK 8:29 AM): My Bets is its own tab (bar: Today, My Bets, Scores, Game Room, News). Picks left the bar; it is reached from the "Cover Story's picks" button on My Bets and "All picks" on Today. Every bet is tagged With CS / Faded CS; settled bets graded from Recent picks show the final score. guard.js and tab_sweep.js reach Picks through its tab link. Next: step 3 weekly race + friends board.
  - v1426 (Dec 23, option A step 1 of 3, Scott OK 7:56 AM): Today opens on a You vs Cover Story scoreboard (bankrolls, this week's records, My bets); games with our side get Ride CS (gold) / Fade CS (white) buttons that open the Play Along sheet; our side has a gold outline + CS tag, your side a white check. Mockup: Visual Refresh canvas, artboard Matchup. Next: step 2 My Bets tab, step 3 weekly race + friends board.
  - v1425 (Dec 23): You vs Cover Story streak chip counts all settled picks and fits on one line.
  - v1424 (Dec 22): picks and Play Along bets on games that left the board (graded card removed, no picks row) grade from dash/recentPicks; fixed Bradley +5 stuck on "Waiting on a grade".
  - v1408-v1423 (Dec 21-22): open Top Picks show Data checked (dash/dataCheck); My bets Your numbers (last 7 days, all time, you vs. the model, highlights, by sport); games without our side get both pick buttons from the market line (graded from the final score), started games say picks are closed; team records on Today's games (Scores style); My bets option A (Won/Lost/Live/Open counts, Live now/Open/Settled rows with scores and cover margins, Pick'em bets show team names); Picks list labels Coming up and Recent results; Data status in Settings; pick cards as a scrolling list; Every game rows with quick picks; How we're doing line; last night's finals until 10 AM; Game Room tile text wraps; leaderboard treats the owner device as signed in; checks close the result pop-up; {data:...} records read through; Picks list also holds golf picks, tracked bets and no-picks-today days; game pop-up side buttons work for moneyline picks; By sport card has an Every game / Top Picks switch (Top Picks since Nov 28). Public data.json also drops old real-money notes (Money Makers, bet streaks, real-bet CLV, bet lines in old status/report).
- Rulebook: newest item A205 (Dec 23), next number A206. New items go at the TOP of NEW ITEMS; the END OF RUN INSTRUCTIONS line stays last.

## Rules added recently (all in NEW ITEMS)
- A189 (Dec 15): no soccer every-game sides; rule freeze until the college formula (cbb-v2) has 150 graded games.
- A190 (Dec 15): formula Top Picks post at the 8:45 AM run at the opening line (the "morning-price test"); quiet NBA rating test (dash/nbaShadow).
- A191 (Dec 15): every Top Pick bets the same 1 unit ($100) from Dec 15; companion tasks read their instructions from code/prompts; soccer build task off.
- A192 (Dec 16): big-gap guardrail. In college basketball, college football, the NFL and the NBA, a pick 4+ points from Pinnacle's line can't be a Top Pick.
- A193 (Dec 17, side chat): DRatings and FEI added to $0 source testing.
- A194 (Dec 17): runs check for any rule saved after the end line and notify Scott; chats re-read the rulebook after every change to confirm placement.
- A195 (Dec 21): 10-point win-chance guardrail for NBA Top Picks; NBA cards record injury sources. Its NBA pause was lifted the same day (A196).
- A196 (Dec 21): college injuries try ESPN team pages, then a news search, and cards say 'not checked' when nothing loads; the college formula stays evidence-only at 150 and is tracked to 300.
- A197 (Dec 21): data check before every build; a sport below its data minimum posts no Top Picks; dash/dataCheck feeds 'Data status' in Settings (v1408); one notification when a source is out two runs in a row; weekly source comparison.
- A198 (Dec 21): Tuesday assessment adds 'What we learned this week' (sport and slice records vs line movement, streaks with luck odds, trackers, up to 3 re-checked ideas, tried-and-didn't-work list in dash/weekLearned).
- A199 (Dec 22): CBB BPI is top-25 only; CBB injuries via news search = yellow; NHL goalies fall back to ESPN probables.
- A200 (Dec 22): Massey Ratings added for CBB (counts toward the data minimum now, star evidence after 2 weeks); RotoWire as third NHL goalie source.
- A201 (Dec 22): college hoops formula (cbb-v2, 84-69 at 153 graded) picks can be ★★ Top Picks on their own, even when other ratings disagree; ★★★ still needs 2+ more evidence groups; flag to Scott if formula-alone picks are under 45% after 50.
- A202 (Dec 22): when a route trips a written stop rule, the run pauses it automatically and notifies Scott ("say undo"); adding or loosening anything still needs his OK via the weekly review with a separate re-check.
- A203 (Dec 22): Top Picks on underdogs getting 7.5+ get their own line in the weekly review (3-7 since Nov 28 vs 11-8 for the rest); stop rule pauses them automatically if under 45% after 30 graded.
- A204 (Dec 22): how to run the A190 NBA shadow: the 3:45 PM pre-build runs tools/nba_shadow.py once a day and saves dash/nbaShadow (created Dec 22; tracking only, never shown).
- A205 (Dec 23): source fixes. NFL Pinnacle line comes from The Odds API first (it had been on DraftKings since Dec 18 because that pull skipped NFL); college injuries go ESPN, then Covers via Firecrawl, then news search; tools/cbb_players.py builds player values from ESPN box scores (replaces Torvik's player stats; testing only, logs cbbOut lines, never changes a pick until Scott OKs it after 30+ graded games). Its data file tools/data/cbb_players.json is topped up by the 3:45 PM pre-build.
- Real-money betting ended Dec 6; bankrolls use standard -110 odds with no fees.

## Scheduled tasks check (Tue Dec 22 2026, 8:30-9:00 PM)
- All 19 running tasks finished their last run without an error; off on purpose: overnight grading (since Dec 11, A187), soccer build (Dec 15), old live-score tasks, old backup.
- Publish public site: push now always goes through the add_repo copy; one missed hour no longer notifies (only when the site is 3+ hours stale or the script or scan held the data back).
- Weekend midday now runs on Sonnet (was Opus).
- Weekly learning and weekly ideas no longer read dash/health and dash/scorecard (stale since Dec 1 and Dec 13); they use recentPicks, levels, apSummary, trackers, dataCheck and nbaShadow.
- Watching: 10:45 AM and 6:45 PM runs drop steps for time (self-check, CBB absence tags, website picks check); the 10:45 AM run listed "Torvik computed" numbers on two for-fun rows.

## Coming up
- Around Jan 10: when Week 18 sets the NFL field, update NFP seeds in app.js and switch the bracket model to our NFL ratings + betting lines.
- Odds API 20K plan ($30/mo) kept; on auto-pay (Scott, Dec 22).
- Jan 1: December Wrapped is built from Pick'em picks.
- Early January: add a 'line moved our way' column to the By sport card (Scott OK Dec 22).
- January: college football opening-line decision after bowl season; NBA rating test report at 30+ graded games.
- Next August (someday list): run the college football formula from week 4 against early-week lines.
