// Cover Story "don't break" list: one line per feature or fix Scott approved, tested on every change.
// Usage: node tools/dont_break.js <site folder> [phone|desk]
// Prints "BROKEN <id>: <what>" for each failure and a last line "dont-break: N checks, M broken".
// To add a line: add an entry to LIST below (id, what Scott asked for, date, and a test). Never delete one
// unless Scott says the feature should go. Started Sun Dec 6 2026 (Scott OK 12:19 PM).
const {chromium, devices} = require('playwright');
const path = require('path'), fs = require('fs');
const R = path.resolve(process.argv[2] || '.'), DEV = process.argv[3] || 'phone';
const JS = fs.readFileSync(path.join(R, 'app.js'), 'utf8');
const has = s => JS.includes(s);

// kind "code": the code that makes the feature work must still be there.
// kind "page": the feature must show in the app (skipped with "n/a" when today's data has nothing to show).
const LIST = [
  {id: 'five-tabs', what: 'Bottom bar: Today, Picks, Scores, Game Room, News (Dec 5)', kind: 'page', test: async p => {
    const t = await p.$$eval('#tabs button', a => a.map(x => x.innerText.trim()));
    return ['Today', 'Picks', 'Scores', 'Game Room', 'News'].every(n => t.some(x => x.includes(n))) || 'tabs are ' + t.join(', ')}},
  {id: 'gameday-header', what: 'Today: "Game Day" header with the calendar icon (Dec 5) in the big gold-tile style (Dec 6)', kind: 'page', test: async p => {
    await tab(p, 'today'); return await p.evaluate(() => {const h = document.querySelector('.mtth.hA'); return !!(h && /Game Day/.test(h.innerText) && h.querySelector('.hic svg')) || 'Game Day header missing or not in the new style'})}},
  {id: 'gameday-banner', what: 'Game Day cards: sport banner across the top (Dec 6)', kind: 'page', test: async p => {
    await tab(p, 'today'); return await p.evaluate(() => {const c = document.querySelectorAll('.tgr .mtg'); if (!c.length) return 'n/a'; return document.querySelectorAll('.tgr .mtg .mtsp').length > 0 || 'no sport banner on Game Day cards'})}},
  {id: 'headers-everywhere', what: 'Section headers: gold icon tile + big bold title on every tab (Dec 6)', kind: 'page', test: async p => {
    const miss = []; for (const t of ['today', 'picks', 'wire', 'arena', 'news']) {await tab(p, t); const n = await p.evaluate(() => document.querySelectorAll('#story .hA').length); if (!n) miss.push(t)}
    return !miss.length || 'no new-style headers on: ' + miss.join(', ')}},
  {id: 'scores-filter', what: 'Scores: the sport filter button is visible (lost Dec 3, restored Dec 6)', kind: 'page', test: async p => {
    await tab(p, 'wire'); return await p.evaluate(() => {const b = document.querySelector('#stflt .lg'); return !!(b && b.getBoundingClientRect().height > 10) || 'filter button not visible'})}},
  {id: 'scores-swipe-rows', what: 'Scores: each sport its own swipe row with its ball icon (Dec 6)', kind: 'page', test: async p => {
    await tab(p, 'wire'); await chip(p, 'Upcoming'); return await p.evaluate(() => {const s = document.querySelectorAll('.wire .lsec'); if (!s.length) return 'n/a'; return (document.querySelectorAll('.wire .hscr').length > 0 && document.querySelectorAll('.wire .lsec .spb').length > 0) || 'sports are not in swipe rows with ball icons'})}},
  {id: 'news-sport-rows', what: 'News: front page with a sideways row per sport and ball icons (Dec 5, Dec 6)', kind: 'page', test: async p => {
    await tab(p, 'news'); return await p.evaluate(() => {const r = document.querySelectorAll('.nwsec'); if (r.length < 2) return 'n/a'; return document.querySelectorAll('.nwt .spb').length > 0 || 'no ball icons on news sport rows'})}},
  {id: 'leans-chips', what: "Picks: Today's Leans with sport chips, ball icons and team shields (Dec 6)", kind: 'page', test: async p => {
    await tab(p, 'picks'); return await p.evaluate(() => {const x = document.querySelector('.zlx'); if (!x) return 'n/a'; return (!!x.querySelector('.z2chips') && !!x.querySelector('.z2r .z2s svg')) || 'leans section is missing chips or shields'})}},
  {id: 'no-real-bets', what: 'No real-money bankroll anywhere: no All your bets, Your Bets or My Bets (Dec 6)', kind: 'page', test: async p => {
    const bad = []; for (const t of ['today', 'picks', 'wire']) {await tab(p, t); const v = await p.evaluate(() => [...document.querySelectorAll('#story *')].filter(e => e.offsetParent && e.children.length === 0 && /^(All your bets|My Bets|Your Bets)$/i.test(e.innerText.trim())).map(e => e.innerText.trim())); bad.push(...v)}
    return !bad.length || 'still showing: ' + [...new Set(bad)].join(', ')}},
  {id: 'pretend-bankroll', what: 'Pretend Cover Story bankroll shows on Today (Dec 2, Dec 6)', kind: 'page', test: async p => {
    await tab(p, 'today'); return await p.evaluate(() => /Bankroll \$[\d,]+/.test(document.body.innerText) || 'no bankroll line on Today')}},
  {id: 'game-room-tiles', what: 'Game Room: CFP Bracket, March Madness, Pick\'em, Fantasy Football, NFL Survivor tiles', kind: 'page', test: async p => {
    await tab(p, 'arena'); await chip(p, 'Home'); const t = await p.evaluate(() => document.querySelector('.pgw') ? document.querySelector('.pgw').innerText : '');
    const need = ['CFP Bracket', 'March Madness', "Pick'em", 'Fantasy', 'Survivor'].filter(n => !t.includes(n)); return !need.length || 'missing tiles: ' + need.join(', ')}},
  {id: 'cfp-bracket', what: 'CFP Bracket: drawn as a real bracket (4 rounds) like March Madness, list one tap away (Dec 6)', kind: 'page', test: async p => {
    await openTile(p, 'CFP Bracket'); return await p.evaluate(() => {const b = document.querySelector('.cfbx'); return !!(b && b.querySelectorAll('.mmbc').length === 4 && document.querySelector('[data-cfl="list"]')) || 'CFP bracket view missing'})}},
  {id: 'right-picks', what: 'CFP: right picks, you vs the model (Dec 6)', kind: 'page', test: async p => {
    await openTile(p, 'CFP Bracket'); return await p.evaluate(() => /Right picks/.test(document.body.innerText) || 'no Right picks line')}},
  {id: 'mm-bracket', what: 'March Madness: bracket view with regions (Dec 3)', kind: 'page', test: async p => {
    await openTile(p, 'March Madness'); return await p.evaluate(() => !!document.querySelector('.mmbx') || (innerWidth >= 900 ? true : 'March Madness bracket view missing'))}},
  {id: 'soccer-live', what: 'Live scores include soccer, all six leagues (Dec 6)', kind: 'code', test: () => ['eng.1', 'esp.1', 'ita.1', 'ger.1', 'fra.1', 'usa.1'].every(l => JS.includes('"' + l + '"')) && has('SOCL9') || 'soccer leagues missing from live scores'},
  {id: 'espn-first-backup', what: 'Live scores: ESPN first, GitHub backup feed only if ESPN fails (Dec 6)', kind: 'code', test: () => has('raw.githubusercontent.com/smubizman/cover-story-site/live/live.json') && has('site.api.espn.com/apis/site/v2/sports/') || 'live-score sources changed'},
  {id: 'started-not-stuck', what: 'A started game never sits on "In progress" without a score (Dec 6)', kind: 'code', test: () => has('Score unavailable') && has('LIVEFB') || 'started-game fallback missing'},
  {id: 'finals-stay', what: 'Finals stay on Game Day: your teams until noon next day, others until 6 AM (Dec 6)', kind: 'code', test: () => /isFavGame\(g\)\?12:6/.test(JS) || 'final-card cutoff changed'},
  {id: 'no-venue-regular', what: 'Only special-site games show a location (Dec 5)', kind: 'code', test: () => has('vn9:r.n?') || 'venue rule changed'},
  {id: 'breaking-fades', what: '"Breaking" label fades after 8 hours (Dec 6)', kind: 'code', test: () => has('8*36e5);/* v1329 "Breaking"') || 'Breaking label rule changed'},
  {id: 'pickem-finals', what: "Pick'em shows the final as soon as ESPN has it (Dec 6)", kind: 'code', test: () => has('g.final||(function(){try{return espnFin(g)}') || "Pick'em final-score rule changed"},
  {id: 'fav-today', what: "Your teams' games show first on Today (the Stars game, Dec 3)", kind: 'page', test: async p => {
    await tab(p, 'today'); return await p.evaluate(() => {const f = document.querySelectorAll('.tgr .mtg.mfav').length, star = /Your teams first/.test(document.body.innerText); return !star ? 'n/a' : (f > 0 || 'favorites line shows but no favorite cards')})}},
];

async function tab(p, t) {await p.click(`nav [data-tab="${t}"], #tabs button[data-tab="${t}"]`); await p.waitForTimeout(900); await p.evaluate(() => scrollTo(0, 0))}
async function chip(p, lab) {const b = await p.$$('.stm button'); for (const x of b) {if ((await x.innerText()).trim() === lab) {await x.click(); await p.waitForTimeout(800); return}}}
async function openTile(p, lab) {await tab(p, 'arena'); await chip(p, 'Home'); const t = await p.$('.pgw >> text=' + lab); if (t) {await t.click(); await p.waitForTimeout(1200)}}

(async () => {
  const b = await chromium.launch();
  const c = await b.newContext({...(DEV === 'phone' ? {...devices['iPhone 13'], deviceScaleFactor: 1} : {viewport: {width: 1366, height: 900}}), timezoneId: 'America/Chicago'});
  const p = await c.newPage(), errs = [];
  p.on('pageerror', e => errs.push(e.message));
  await p.addInitScript(() => {try {localStorage.setItem('cs-tour-v1', '1')} catch (e) {}});
  await p.route('https://site.test/**', r => {let u = new URL(r.request().url()).pathname; if (u === '/') u = '/index.html'; const f = path.join(R, u); if (!fs.existsSync(f)) return r.fulfill({status: 404, body: ''}); r.fulfill({contentType: u.endsWith('.js') ? 'application/javascript' : u.endsWith('.css') ? 'text/css' : u.endsWith('.json') ? 'application/json' : 'text/html; charset=utf-8', body: fs.readFileSync(f)})});
  await p.route(/espn\.com|githubusercontent\.com/, r => r.fulfill({status: 503, body: ''}));
  await p.goto('https://site.test/'); await p.waitForTimeout(6000);
  let broken = 0, na = 0;
  for (const x of LIST) {
    let r; try {r = x.kind === 'code' ? x.test() : await x.test(p)} catch (e) {r = 'test failed to run: ' + e.message.slice(0, 120)}
    if (r === 'n/a') {na++; continue}
    if (r !== true) {broken++; console.log('BROKEN ' + x.id + ': ' + x.what + ' -> ' + r)}
  }
  if (errs.length) {broken++; console.log('BROKEN script-errors: ' + errs.slice(0, 3).join(' | '))}
  console.log(`dont-break (${DEV}): ${LIST.length} checks, ${broken} broken, ${na} not testable with today's data`);
  await b.close(); process.exit(broken ? 1 : 0);
})().catch(e => {console.log('BROKEN dont-break could not run: ' + e.message); process.exit(1)});
