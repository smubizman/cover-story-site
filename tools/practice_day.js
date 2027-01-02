// Cover Story practice-day check (Scott OK Fri Dec 25 2026 6:58 AM, after a week of breaks that only showed
// with certain data or screen sizes). Replays the same recorded day (tools/practice/day/) with the clock fixed,
// 13 open bets saved, on an upright phone, two sideways phones and two computer widths, and prints one PROBLEM
// line for each thing that looks broken. tools/compare.sh runs it on the version before and after a change.
// The recorded day (Dec 25 2026, 6:58 AM CT) has: bowl games in Last night, a pick written with the full team
// name (Los Angeles Rams +5), today's NBA games still saying "Pick at 8:45 AM", NFL games with our side.
// Usage: node tools/practice_day.js <site_dir> [quick]
const {chromium} = require('playwright');
const path = require('path'), fs = require('fs');
const dir = path.resolve(process.argv[2] || '.'), quick = process.argv[3] === 'quick';
const day = path.join(__dirname, 'practice', process.env.PDAY || 'day');
const R = JSON.parse(fs.readFileSync(path.join(day, 'responses.json'))), WH = JSON.parse(fs.readFileSync(path.join(day, 'when.json'))), when = WH.at;
const strip = u => { try { const x = new URL(u); x.searchParams.delete('t'); x.searchParams.delete('_'); return x.toString(); } catch (e) { return u; } };
const RS = {}; Object.keys(R).forEach(u => { RS[strip(u)] = R[u]; });
const SIZES = [
  ['phone', {viewport: {width: 390, height: 844}, deviceScaleFactor: 2, isMobile: true, hasTouch: true}],
  ['sideways phone', {viewport: {width: 765, height: 538}, deviceScaleFactor: 2, isMobile: true, hasTouch: true}],
  ['wide sideways phone', {viewport: {width: 960, height: 540}, deviceScaleFactor: 2, isMobile: true, hasTouch: true}],
  ['small computer', {viewport: {width: 952, height: 800}}],
  ['computer', {viewport: {width: 1280, height: 900}}]];
function bets() { const o = {v: 1, b: {}}, st = new Date(Date.parse(when) + 3 * 864e5).toISOString();
  for (let i = 0; i < 13; i++) o.b['t' + i] = {id: 'nfl|PA' + i + '|PB' + i + '|' + st, lab: 'PA' + i + ' −3', amt: 100, sp: 'nfl', st, at: when, side: 'm'}; return JSON.stringify(o); }
(async () => {
  const b = await chromium.launch(), probs = [];
  for (const [nm, opt] of (quick ? SIZES.slice(0, 2) : SIZES)) {
    const c = await b.newContext({...opt, timezoneId: 'America/Chicago'});
    await c.route('**/*', r => {
      const u = r.request().url();
      if (u.startsWith('https://site.test/')) { const pn = new URL(u).pathname.slice(1) || 'index.html'; const f = pn === 'data.json' ? path.join(day, 'data.json') : path.join(dir, pn); return fs.existsSync(f) && fs.statSync(f).isFile() ? r.fulfill({path: f}) : r.fulfill({status: 404, body: ''}); }
      if (/supabase\.co/.test(u)) return r.fulfill({status: 200, contentType: 'application/json', headers: {'access-control-allow-origin': '*'}, body: '[]'});
      const hit = R[u] || RS[strip(u)];
      if (hit) return r.fulfill({status: 200, body: Buffer.from(hit.b, 'base64'), headers: {'content-type': hit.ct, 'access-control-allow-origin': '*'}});
      return r.fulfill({status: 404, body: ''});
    });
    const p = await c.newPage(), P = x => probs.push(nm + ' · ' + x);
    p.on('pageerror', e => P('script error: ' + e.message.slice(0, 140)));
    await p.clock.install({time: new Date(when)});
    await p.addInitScript(s => { try { if (!localStorage.getItem('cs-pd')) { localStorage.setItem('cs-pa-v1', s); localStorage.setItem('cs-tour-v1', '1'); localStorage.setItem('cs-pd', '1'); } } catch (e) {} new MutationObserver(() => { document.querySelectorAll('.ov').forEach(o => { if (o.querySelector('.rv')) o.remove(); }); }).observe(document, {subtree: true, childList: true}); }, bets());
    await p.goto('https://site.test/index.html'); await p.waitForTimeout(6000);
    // live scores load on the first refresh; nudge it now instead of waiting a minute
    await p.evaluate(() => document.dispatchEvent(new Event('visibilitychange'))); await p.waitForTimeout(6000);
    const look = async (tab, scrolled) => (await p.evaluate(([tab, scrolled]) => {
      const out = [], vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
      const W = document.documentElement.clientWidth;
      if (document.documentElement.scrollWidth > W + 1) out.push(tab + ': page scrolls sideways (' + document.documentElement.scrollWidth + ' wide on a ' + W + ' screen)');
      const rc = s => { const e = document.querySelector(s); return e && vis(e) ? e.getBoundingClientRect() : null; };
      const pill = rc('#bankpill'), gear = rc('#gearb'), srch = rc('#srchb');
      const ov = (a, c) => a && c && Math.min(a.right, c.right) - Math.max(a.left, c.left) > 4 && Math.min(a.bottom, c.bottom) - Math.max(a.top, c.top) > 4;
      if (pill) { if (pill.width > 260) out.push(tab + ': bankroll pill stretched (' + Math.round(pill.width) + 'px wide)'); if (pill.width < 50) out.push(tab + ': bankroll pill squeezed (' + Math.round(pill.width) + 'px wide)'); if (ov(pill, gear) || ov(pill, srch)) out.push(tab + ': bankroll pill sits on the gear or search button'); if (pill.right > W + 1 || pill.left < -1) out.push(tab + ': bankroll pill runs off the screen'); }
      // chip row: each visible chip must be the top thing on screen at its own middle (not hidden under the top bar)
      const sb = document.querySelector('.stbar'), stuck = sb && /sticky|fixed/.test(getComputedStyle(sb).position);
      if (stuck || !scrolled) document.querySelectorAll('.stbar .stm button').forEach(e => { if (!vis(e) || e.offsetParent === null || /^(CFP|NFL|March Madness)$/.test(e.innerText.trim())) return; const r = e.getBoundingClientRect(); /* the three bracket chips are hidden in Game Room a moment after it opens (v1443) */ if (r.bottom < 0 || r.top > innerHeight || r.right < 0 || r.left > W) return; /* a chip scrolled partly out of the chip row (the row scrolls sideways) is checked on the part you can see; one scrolled fully out is skipped */ const sr = (e.closest('.stm') || e.parentElement).getBoundingClientRect(), lo = Math.max(2, r.left, sr.left) + 2, hi = Math.min(W - 2, r.right, sr.right) - 2; if (hi - lo < 8) return; const x = (lo + hi) / 2, y = r.top + r.height / 2; const t = document.elementFromPoint(x, y); if (t && !e.contains(t) && !t.closest('.stm')) out.push(tab + (scrolled ? ' (scrolled)' : '') + ': chip "' + e.innerText.trim() + '" is covered by ' + (t.id ? '#' + t.id : t.className ? '.' + String(t.className).split(' ')[0] : t.tagName)); });
      document.querySelectorAll('.lnfn,.tnS-nm,.bgt>b,.z3n,.sb2n').forEach(e => { const row = e.closest('button,.lnfg,.tnr,.bug,.mtg,.card') || e.parentElement; if (!row || !vis(row)) return; const t = (e.textContent || '').trim(); if (t.length > 2 && e.getBoundingClientRect().width < 24) out.push(tab + ': team name squeezed out: ' + t.slice(0, 30)); });
      return out; }, [tab, scrolled])).forEach(P);
    for (const t of ['today', 'wire', 'arena']) {
      await p.evaluate(t => { const x = document.querySelector('nav [data-tab="' + t + '"]'); x && x.click(); window.scrollTo(0, 0); }, t); await p.waitForTimeout(1500);
      if (t === 'today' && WH.lastNight !== false && !(await p.waitForSelector('.lnf .evl', {timeout: 15000}).catch(() => null))) P('practice day did not load (no bowl games in Last night on Home)');
      if (t === 'today' && WH.lastNight === false && !(await p.waitForSelector('.tnl .tnr', {timeout: 15000}).catch(() => null))) P('practice day did not load (no games in Today\'s games on Home)');
      await look(t, false);
      // Jan 1 2027 (Scott OK 3:44 PM): a big game's event label must show wherever the game row shows
      (await p.evaluate('(' + require('./practice/label_check.js').toString() + ')(' + JSON.stringify(t) + ')')).forEach(P);
      // v1482 results audit (Scott, Dec 29 10:38-10:42 AM): every graded item matches its final score and its own line
      if (nm === 'phone' && t === 'today') (await p.evaluate('(' + require('./practice/grade_audit.js').toString() + ')()')).forEach(P);
      // v1479 repeat detector (Scott, Dec 29 9:27 AM): the same amount or sentence in two places on one screen
      if (nm === 'phone') (await p.evaluate('(' + require('./practice/repeat_check.js').toString() + ')(' + JSON.stringify(t) + ')')).forEach(P);
      await p.evaluate(() => window.scrollTo(0, 700)); await p.waitForTimeout(600); await look(t, true);
      await p.evaluate(() => window.scrollTo(0, 0));
      if (nm !== 'phone' || t === 'arena') continue;
      // every game that hasn't started opens with two bet buttons
      const n = await p.evaluate(() => document.querySelectorAll('[data-act=game]').length);
      for (let i = 0, done = 0; i < n && done < 30; i++) {
        const g = await p.evaluate(i => { const r = document.querySelectorAll('[data-act=game]')[i]; if (!r || r.offsetParent === null || r.closest('.lnf')) return null; const tx = r.innerText.replace(/\s+/g, ' ').trim(); if (/\bFinal\b|\bLive\b|\bQ[1-4]\b|\bHalf\b|\bOT\b|\d+(st|nd|rd|th)\b/i.test(tx)) return null; r.click(); return tx.slice(0, 50); }, i);
        if (!g) continue; done++; await p.waitForTimeout(500);
        const k = await p.evaluate(() => { const o = document.querySelector('.ov'); if (!o) return -1; const n2 = o.querySelectorAll('[data-pa=open]').length, st = /picks are closed|no betting line for this game yet/i.test(o.innerText); document.querySelectorAll('.ov').forEach(x => x.remove()); return st ? 2 : n2; });
        if (k < 2) P((t === 'today' ? 'Home' : 'Scores') + ': game has no bet buttons: ' + g);
      }
      // v1476 (Scott, Dec 29 5:00 AM: Heat at Mavericks had no bet buttons and no reason before the first build): a game we have
      // no row or line for must still get two bet buttons or a plain reason, never a blank spot
      if (t === 'today') {
        const blank = await p.evaluate(() => { try { const g = {sp: 'nba', a: 'PDX1', h: 'PDX2', an: 'Practice One', hn: 'Practice Two', start: new Date(Date.now() + 9 * 36e5).toISOString()}; const h = window.paGame(g) || ''; return /data-pa="open"/.test(h) || /no betting line/i.test(h) ? '' : 'empty'; } catch (e) { return 'error ' + e.message; } });
        if (blank) P('Home: a game with no line yet shows a blank bet area (' + blank + ')');
      }
      // v1474 (Scott, Dec 28 4:54 PM): in one game pop-up, bet, change, remove and bet again without closing it
      if (t === 'today') {
        const step = async s => { await p.evaluate(s => { const e = [...document.querySelectorAll(s)].pop(); e && e.click(); }, s); await p.waitForTimeout(500); };
        const opened = await p.evaluate(() => { const r = [...document.querySelectorAll('[data-act=game]')].find(r => r.offsetParent !== null && !r.closest('.lnf') && !/\bFinal\b|\bLive\b|\bQ[1-4]\b|\bHalf\b|\bOT\b|\d+(st|nd|rd|th)\b/i.test(r.innerText)); if (!r) return null; r.click(); return r.innerText.replace(/\s+/g, ' ').trim().slice(0, 40); });
        await p.waitForTimeout(600);
        const state = () => p.evaluate(() => { const o = document.querySelector('.ov'); if (!o) return 'closed'; return /You’re in for/.test(o.innerText) ? 'in' : o.querySelectorAll('.pagame [data-pa=open]').length >= 2 ? 'sides' : 'none'; });
        if (opened && await state() === 'sides') {
          await step('.ov .pagame [data-pa=open]'); await step('.pasheet [data-pa=place]');
          if (await state() !== 'in') P('Home: game pop-up does not show the bet right after placing it: ' + opened);
          await step('.ov .pagame [data-pa=open]'); await step('.pasheet [data-pa=remove]');
          if (await state() !== 'sides') P('Home: after removing a bet the game pop-up has no bet buttons: ' + opened);
          await step('.ov .pagame [data-pa=open]'); await step('.pasheet [data-pa=place]');
          if (await state() !== 'in') P('Home: could not bet again after removing a bet: ' + opened);
          // v1475: switch the bet to the other side from the Change screen
          const lab = () => p.evaluate(() => { try { return Object.values(JSON.parse(localStorage.getItem('cs-pa-v1')).b).map(x => x.id + '=' + x.lab).sort().join(','); } catch (e) { return ''; } });
          const before = await lab(); await step('.ov .pagame [data-pa=open]');
          if (!(await p.evaluate(() => !!document.querySelector('.pasheet .paswitch')))) P('Home: the Change screen has no button to switch sides: ' + opened);
          else { await step('.pasheet .paswitch'); await step('.pasheet [data-pa=place]'); if ((await lab()) === before || await state() !== 'in') P('Home: switching a bet to the other side did not work: ' + opened); }
          await step('.ov .pagame [data-pa=open]'); await step('.pasheet [data-pa=remove]');
        }
        await p.evaluate(() => document.querySelectorAll('.ov').forEach(x => x.remove()));
      }
    }
    await c.close();
  }
  // v1479 early-morning pass (Scott, Dec 29: Heat at Mavericks had no bet buttons at 5 AM; Today said "No more games today"):
  // the same recorded ESPN answers, but the 4:04 AM data.json and the clock at 5:15 AM, before the first update of the day
  {
    const ed = path.join(__dirname, 'practice', 'early'), ewhen = JSON.parse(fs.readFileSync(path.join(ed, 'when.json'))).at;
    const c = await b.newContext({...SIZES[0][1], timezoneId: 'America/Chicago'}), P = x => probs.push('early-morning phone · ' + x);
    await c.route('**/*', r => {
      const u = r.request().url();
      if (u.startsWith('https://site.test/')) { const pn = new URL(u).pathname.slice(1) || 'index.html'; const f = pn === 'data.json' ? path.join(ed, 'data.json') : path.join(dir, pn); return fs.existsSync(f) && fs.statSync(f).isFile() ? r.fulfill({path: f}) : r.fulfill({status: 404, body: ''}); }
      if (/supabase\.co/.test(u)) return r.fulfill({status: 200, contentType: 'application/json', headers: {'access-control-allow-origin': '*'}, body: '[]'});
      const hit = R[u] || RS[strip(u)];
      if (hit) return r.fulfill({status: 200, body: Buffer.from(hit.b, 'base64'), headers: {'content-type': hit.ct, 'access-control-allow-origin': '*'}});
      return r.fulfill({status: 404, body: ''});
    });
    const p = await c.newPage(); p.on('pageerror', e => P('script error: ' + e.message.slice(0, 140)));
    await p.clock.install({time: new Date(ewhen)});
    await p.addInitScript(() => { try { localStorage.setItem('cs-tour-v1', '1'); } catch (e) {} });
    await p.goto('https://site.test/index.html'); await p.waitForTimeout(6000);
    await p.evaluate(() => document.dispatchEvent(new Event('visibilitychange'))); await p.waitForTimeout(5000);
    for (const t of ['today', 'wire', 'arena']) {
      await p.evaluate(t => { const x = document.querySelector('nav [data-tab="' + t + '"]'); x && x.click(); window.scrollTo(0, 0); }, t); await p.waitForTimeout(1500);
      (await p.evaluate('(' + require('./practice/repeat_check.js').toString() + ')(' + JSON.stringify(t) + ')')).forEach(P);
      if (t === 'today') {
        const txt = await p.evaluate(() => (document.querySelector('.stcard.on .stin') || document.body).innerText);
        if (/No more games today/.test(txt)) P('Home says "No more games today" before the first update of the day');
        // every game that hasn't started opens with bet buttons or a plain reason
        const bad = await p.evaluate(async () => { const out = []; const rows = [...document.querySelectorAll('[data-act=game]')].filter(r => r.offsetParent !== null && !/\bFinal\b|\bLive\b/.test(r.innerText)).slice(0, 12);
          for (const r of rows) { r.click(); await new Promise(z => setTimeout(z, 400)); const o = document.querySelector('.ov'); if (o) { const ok = o.querySelectorAll('[data-pa=open]').length >= 2 || /picks are closed|no betting line for this game yet|You’re in for/i.test(o.innerText); if (!ok) out.push(r.innerText.replace(/\s+/g, ' ').trim().slice(0, 40)); } document.querySelectorAll('.ov').forEach(x => x.remove()); } return out; });
        bad.forEach(g => P('game pop-up has no bet buttons and no reason: ' + g));
      }
    }
    await c.close();
  }
  await b.close();
  [...new Set(probs)].forEach(x => console.log('PROBLEM ' + x));
  console.log('practice day done: ' + new Set(probs).size + ' problems');
})().catch(e => { console.log('PROBLEM practice day could not run: ' + e.message.slice(0, 160)); process.exit(1); });
