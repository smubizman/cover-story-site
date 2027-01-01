// Live audit (Scott, Tue Dec 29 2026 10:41-10:42 AM: "I've asked for so many checks and so many fixes and yet they just keep happening").
// Opens the site from <site_dir> with today's real scores and Scott's own saved bets and Pick'em picks (read-only: the app's
// owner view pulls them from the public picks table; nothing is written, nobody is signed in), then:
//  - re-grades every graded item from the final score and its own line (tools/practice/grade_audit.js)
//  - looks for the same amount or sentence twice on every tab and chip (tools/practice/repeat_check.js)
//  - checks every big game that has an event label shows it (tools/practice/label_check.js)
//  - opens every upcoming game on Home and checks it has bet buttons or a reason
// Prints one PROBLEM line per finding and "live audit done: N problems". Usage: node tools/live_audit.js <site_dir>
const {chromium} = require('playwright'); const path = require('path'), fs = require('fs');
const dir = path.resolve(process.argv[2] || '.');
const audit = require('./practice/grade_audit.js').toString(), rep = require('./practice/repeat_check.js').toString(), lab = require('./practice/label_check.js').toString();
(async () => {
  const b = await chromium.launch(), probs = [], P = x => probs.push(x);
  const c = await b.newContext({viewport: {width: 390, height: 844}, deviceScaleFactor: 2, isMobile: true, hasTouch: true, timezoneId: 'America/Chicago'});
  await c.route('**/*', r => { const u = r.request().url(); if (u.startsWith('https://site.test/')) { const pn = new URL(u).pathname.slice(1) || 'index.html'; const f = path.join(dir, pn); return fs.existsSync(f) && fs.statSync(f).isFile() ? r.fulfill({path: f}) : r.fulfill({status: 404, body: ''}); }
    if (r.request().method() !== 'GET' && /supabase\.co/.test(u)) return r.fulfill({status: 403, body: ''}); /* read-only */ return r.continue(); });
  const p0 = await c.newPage();
  await c.addInitScript(() => { try { if (!localStorage.getItem('cs-la')) { localStorage.setItem('cs-owner-dev', '1'); localStorage.setItem('cs-tour-v1', '1'); localStorage.setItem('cs-la', '1'); } } catch (e) {} });
  await p0.goto('https://site.test/index.html', {waitUntil: 'domcontentloaded'}); await p0.waitForTimeout(14000); await p0.close();
  // a second page uses the bets and picks the first one pulled
  const p = await c.newPage(); p.on('pageerror', e => P('script error: ' + e.message.slice(0, 140)));
  // Jan 1 2027: a newer save pulled from the owner's account reloads the page (normal sync); ride through it instead of failing the whole audit
  const ev0 = p.evaluate.bind(p); p.evaluate = async (...a) => { for (let k = 0; ; k++) { try { return await ev0(...a); } catch (e) { if (k < 3 && /context was destroyed|navigation/i.test(e.message)) { await p.waitForLoadState('domcontentloaded').catch(() => {}); await p.waitForTimeout(12000); continue; } throw e; } } };
  await p.goto('https://site.test/index.html', {waitUntil: 'domcontentloaded', timeout: 60000}); await p.waitForTimeout(14000);
  (await p.evaluate('(' + audit + ')()')).forEach(x => P('results · ' + x));
  const n = await p.evaluate(() => { try { const o = JSON.parse(localStorage.getItem('cs-pa-v1') || '{}'); return Object.keys(o.b || {}).length + ' bets, ' + (window.csPkAudit ? window.csPkAudit().length : 0) + " Pick'em picks"; } catch (e) { return '?'; } });
  const tabs = await p.evaluate(() => [...document.querySelectorAll('nav [data-tab]')].map(x => x.getAttribute('data-tab')));
  console.log('loaded; ' + n); for (const t of tabs) { console.log('tab ' + t);
    await p.evaluate(t => { document.querySelector('nav [data-tab="' + t + '"]').click(); window.scrollTo(0, 0); }, t); await p.waitForTimeout(1500);
    const chips = await p.evaluate(() => [...document.querySelectorAll('.stbar .stm button')].filter(e => e.offsetParent !== null).length);
    for (let i = 0; i < Math.max(1, chips); i++) {
      const nm = await p.evaluate(i => { const e = [...document.querySelectorAll('.stbar .stm button')].filter(e => e.offsetParent !== null)[i]; if (e) e.click(); return e ? e.innerText.trim() : ''; }, i); await p.waitForTimeout(1000);
      console.log('  chip ' + nm); (await Promise.race([p.evaluate('(' + rep + ')(' + JSON.stringify(t + (nm ? '/' + nm : '')) + ')'), new Promise(z => setTimeout(() => z(['(repeat check took too long)']), 20000))])).forEach(x => P('repeat · ' + x));
      (await p.evaluate('(' + lab + ')(' + JSON.stringify(t + (nm ? '/' + nm : '')) + ')')).forEach(x => P('label · ' + x));
    }
  }
  await p.evaluate(() => { document.querySelector('nav [data-tab="today"]').click(); }); await p.waitForTimeout(1500);
  const bad = await p.evaluate(async () => { const out = []; const rows = [...document.querySelectorAll('[data-act=game]')].filter(r => r.offsetParent !== null && !/\bFinal\b|\bLive\b|\bQ[1-4]\b|\bHalf\b|\bOT\b/.test(r.innerText)).slice(0, 25);
    for (const r of rows) { r.click(); await new Promise(z => setTimeout(z, 450)); const o = document.querySelector('.ov'); if (o) { const ok = o.querySelectorAll('[data-pa=open]').length >= 2 || /picks are closed|no betting line for this game yet|You’re in for/i.test(o.innerText); if (!ok) out.push(r.innerText.replace(/\s+/g, ' ').trim().slice(0, 40)); } document.querySelectorAll('.ov').forEach(x => x.remove()); } return out; });
  bad.forEach(g => P('game pop-up has no bet buttons and no reason: ' + g));
  await b.close();
  console.log('looked at ' + n);
  [...new Set(probs)].forEach(x => console.log('PROBLEM ' + x)); console.log('live audit done: ' + new Set(probs).size + ' problems');
})().catch(e => { console.log('PROBLEM live audit could not run: ' + e.message.slice(0, 160)); process.exit(1); });
