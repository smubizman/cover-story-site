// Home sense check against the real, current data (Scott, Wed Dec 30 2026 9:16-9:24 AM: "Why are there so many mistakes
// and so many breakages on this app?" / "Let's go with all of your picks here"). Runs right after the picks are published
// (9:15 AM and 5:15 PM) and asks the questions Scott would ask looking at Home: is the data fresh, are today's games there,
// do today's Top Picks show, and does any line name a time that has already passed?
// Usage: node tools/home_check.js <site_dir>   Prints one PROBLEM line per finding and "home check done: N problems".
const {chromium} = require('playwright'); const path = require('path'), fs = require('fs'), cp = require('child_process');
const dir = path.resolve(process.argv[2] || '.');
const P = [], add = x => P.push(x);
const ct = d => new Date(new Date(d).toLocaleString('en-US', {timeZone: 'America/Chicago'}));
const now = new Date(), nowCT = ct(now), mins = nowCT.getHours() * 60 + nowCT.getMinutes();
const dayCT = d => { const x = ct(d); return x.getFullYear() + '-' + (x.getMonth() + 1) + '-' + x.getDate(); };
(async () => {
  const d = JSON.parse(fs.readFileSync(path.join(dir, 'data.json'), 'utf8'));
  // 1. fresh data (the site publishes hourly at :03)
  const age = (now - new Date(d.built)) / 6e4; if (!(age < 80)) add('data.json is ' + Math.round(age) + ' minutes old (built ' + d.built + ')');
  // 2. the data's own shape check
  try { const out = cp.execFileSync('python3', ['-I', path.join(dir, 'tools/data_check.py'), path.join(dir, 'data.json')], {encoding: 'utf8'}).trim(); out.split('\n').filter(Boolean).forEach(l => add('data: ' + l)); } catch (e) { add('data check could not run: ' + String(e.message).slice(0, 120)); }
  const J = x => (x && x.json) || (x && x.data) || x || {};
  const today = dayCT(now);
  const mg = (J(d.dash.myGames).g || []).filter(g => dayCT(g.start) === today && new Date(g.start) > now);
  const picksToday = (J(d.dash.buyStrip).live || []).filter(p => p && p.start && dayCT(p.start) === today && !p.void);
  // 3. open Home with that data at the real time
  const b = await chromium.launch();
  const c = await b.newContext({viewport: {width: 390, height: 844}, deviceScaleFactor: 2, isMobile: true, hasTouch: true, timezoneId: 'America/Chicago'});
  await c.route('**/*', r => { const u = r.request().url(); if (u.startsWith('https://site.test/')) { const f = path.join(dir, new URL(u).pathname.slice(1) || 'index.html'); return fs.existsSync(f) ? r.fulfill({path: f}) : r.fulfill({status: 404, body: ''}); }
    if (r.request().method() !== 'GET' && /supabase\.co/.test(u)) return r.fulfill({status: 403, body: ''}); return r.continue(); });
  await c.addInitScript(() => { try { localStorage.setItem('cs-tour-v1', '1'); } catch (e) {} });
  const p = await c.newPage(); p.on('pageerror', e => add('script error: ' + e.message.slice(0, 140)));
  await p.goto('https://site.test/index.html', {waitUntil: 'domcontentloaded', timeout: 60000}); await p.waitForTimeout(12000);
  const h = await p.evaluate(() => { const t = s => [...document.querySelectorAll(s)].map(e => e.innerText.trim()).join(' | ');
    return {tnx: t('.tnx'), tnnp: t('.tnnp'), cover: !!document.querySelector('.cvr'), text: (document.querySelector('.stcard.on') || document.body).innerText}; });
  await b.close();
  if (mg.length && /No more games today/.test(h.tnx)) add('Home says "No more games today" but ' + mg.length + ' games start later today (e.g. ' + mg[0].away.abbr + ' @ ' + mg[0].home.abbr + ')');
  if (picksToday.length && /No Top Picks yet today/.test(h.tnnp)) add('Home says "No Top Picks yet today" but the data has ' + picksToday.length + ' Top Picks for today');
  if (picksToday.length && !h.cover) add("today's Top Picks exist but Home shows no Today's cover card");
  const past = [['8:45 AM', 530], ['4:45 PM', 1010]].filter(([lab, m]) => mins > m && new RegExp('next at ' + lab + '(?! tomorrow)').test(h.text));
  past.forEach(([lab]) => add('Home still says "next at ' + lab + '" after ' + lab));
  if (/\bundefined\b|\bNaN\b|\[object Object\]/.test(h.text)) add('Home shows broken text (undefined/NaN)');
  console.log('home: ' + mg.length + ' games later today, ' + picksToday.length + ' Top Picks today, data ' + Math.round(age) + ' min old');
  [...new Set(P)].forEach(x => console.log('PROBLEM ' + x)); console.log('home check done: ' + new Set(P).size + ' problems');
})().catch(e => { console.log('PROBLEM home check could not run: ' + e.message.slice(0, 160)); process.exit(1); });
