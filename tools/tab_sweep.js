// Cover Story tab sweep: opens every tab and every sub-page (chips) on a phone or computer
// and prints one line per problem it finds. No output lines starting with "PROBLEM" = clean.
// Usage: node tools/tab_sweep.js <site_dir> [phone|desk]
// Added Sun Dec 6 2026 (Scott OK'd) after a review found a crushed Friends card, a doubled
// sign-in note and a grayed-out tile that the scroll check could not see.
const {chromium, devices} = require('playwright');
const path = require('path'), fs = require('fs');
const dir = path.resolve(process.argv[2] || '.'), dev = process.argv[3] || 'phone';
(async () => {
  const b = await chromium.launch();
  const opt = dev === 'phone' ? {...devices['iPhone 13'], deviceScaleFactor: 1} : {viewport: {width: 1280, height: 900}};
  const c = await b.newContext({...opt, timezoneId: 'America/Chicago'});
  const p = await c.newPage(), probs = [];
  /* v1414: the won/lost result pop-up shows only when picks were graded since the last visit, so it appears on some test runs and not others and blocks clicks; the checks close it */
  await p.addInitScript(() => { try { new MutationObserver(()=>{document.querySelectorAll('.ov').forEach(o=>{if(o.querySelector('.rv'))o.remove()})}).observe(document,{subtree:true,childList:true}); } catch (e) {} });
  p.on('pageerror', e => probs.push('script error: ' + e.message.slice(0, 160)));
  await p.route('https://site.test/**', r => {
    const u = new URL(r.request().url());
    const f = path.join(dir, u.pathname.replace(/^\//, '') || 'index.html');
    const ff = fs.existsSync(f) && fs.statSync(f).isFile() ? f : path.join(dir, 'index.html');
    r.fulfill({body: fs.readFileSync(ff), contentType: ff.endsWith('.js') ? 'application/javascript' : ff.endsWith('.css') ? 'text/css' : ff.endsWith('.json') ? 'application/json' : 'text/html'});
  });
  await p.goto('https://site.test/index.html');
  await p.waitForTimeout(9000);
  const scan = async name => {
    await p.waitForTimeout(900);
    const out = await p.evaluate(() => {
      const R = [], vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity > 0.05; };
      const card = document.querySelector('.stcard.on') || document.querySelector('#story') || document.body;
      const txt = card.innerText;
      txt.split('\n').forEach(l => { if (/\bundefined\b|\bNaN\b|\[object |\bInfinity\b/.test(l)) R.push('bad value: "' + l.trim().slice(0, 80) + '"'); });
      // squeezed text: a block of words forced into a very narrow column
      card.querySelectorAll('div,span,p,small').forEach(e => {
        if (!vis(e) || e.children.length > 3) return;
        const t = (e.innerText || '').trim(), r = e.getBoundingClientRect();
        if (t.length > 50 && r.width < 110 && r.height > 120 && t.split(/\s+/).length > 8) R.push('squeezed text (' + Math.round(r.width) + 'px wide): "' + t.slice(0, 50).replace(/\s+/g, ' ') + '…"');
      });
      // the same notice shown twice
      const seen = {};
      card.querySelectorAll('.soon b,.aempty b,h2,h3').forEach(e => { if (!vis(e)) return; const t = e.innerText.trim(); if (t.length > 12) { if (seen[t]) R.push('shown twice: "' + t.slice(0, 60) + '"'); seen[t] = 1; } });
      // a tappable tile or button that looks switched off (faded) without being disabled
      card.querySelectorAll('button,a').forEach(e => {
        if (!vis(e) || e.disabled) return;
        const o = +getComputedStyle(e).opacity, bs = e.querySelectorAll('b');
        let inner = bs.length ? 0 : 1; // every bold label in it faded = the whole tile looks off (a faded losing team alone is fine)
        bs.forEach(x => { inner = Math.max(inner, +getComputedStyle(x.parentElement).opacity); });
        if ((o < 0.6 || inner < 0.6) && (e.innerText || '').trim().length > 12 && e.getBoundingClientRect().height > 50) R.push('looks switched off: "' + e.innerText.trim().slice(0, 40).replace(/\s+/g, ' ') + '"');
      });
      // pictures and icons that did not load
      card.querySelectorAll('img').forEach(e => { if (vis(e) && e.complete && e.naturalWidth === 0) R.push('picture did not load: ' + (e.alt || e.src.split('/').pop()).slice(0, 50)); });
      // team shields with no team letters on them
      card.querySelectorAll('svg').forEach(e => { const r = e.getBoundingClientRect(); if (vis(e) && r.width > 30 && r.height > 30 && !e.querySelector('path,circle,rect,polygon,polyline,line,ellipse,text,use,image')) R.push('blank icon'); });
      // game cards: every team has a record, centered under its name (added Sun Dec 6 2026 after UTSA showed no record and records sat off center)
      card.querySelectorAll('.bug .bgt').forEach(e => {
        if (!vis(e)) return;
        const nm = e.querySelector('b'), rc = e.querySelector('small');
        const who = (nm && nm.innerText.trim()) || '?';
        if (!rc || !rc.innerText.trim()) { if (!e.closest('.lfeat,.golf')) R.push('team with no record: ' + who); return; }
        const a = nm.getBoundingClientRect(), r = document.createRange(); r.selectNodeContents(rc); const b = r.getBoundingClientRect();
        if (a.width && b.width && Math.abs((a.left + a.width / 2) - (b.left + b.width / 2)) > 5) R.push('record off center under ' + who + ' (' + Math.round((b.left + b.width / 2) - (a.left + a.width / 2)) + 'px)');
      });
      // a game that has a betting line but no chance bar
      card.querySelectorAll('.mtg').forEach(e => {
        if (!vis(e) || !e.querySelector('.bgm.pre') || e.querySelector('.bgb')) return;
        const c2 = e.cloneNode(true); c2.querySelectorAll('.mtm,.mtsp,.nxinfo').forEach(x => x.remove());
        if (/\b[A-Z]{2,5} ?[−+-]\d/.test(c2.textContent)) R.push('game with a line but no chance bar: ' + e.innerText.replace(/\s+/g, ' ').slice(0, 40));
      });
      // v1458 (Dec 25, bowl names in Last night squeezed the team names to nothing): a team name with text that is squeezed too narrow to read
      document.querySelectorAll('.lnfn,.tnS-nm,.bgt>b,.z3n,.sb2n').forEach(e => { const row = e.closest('button,.lnfg,.tnr,.bug,.mtg,.card') || e.parentElement; if (!row || !vis(row)) return; const t = (e.textContent || '').trim(); const w = e.getBoundingClientRect().width; if (t.length > 2 && w < 24) R.push('team name squeezed out: ' + t.slice(0, 30)); });
      if (txt.trim().length < 80) R.push('page is nearly empty');
      return [...new Set(R)].slice(0, 6);
    });
    out.forEach(x => probs.push(name + ': ' + x));
  };
  const tabs = await p.$$eval('nav [data-tab]', a => a.map(x => x.getAttribute('data-tab')));
  if (!tabs.includes('picks')) tabs.splice(2, 0, 'picks'); // v1427: Picks left the bar; still swept (reached from My Bets)
  const label = {today: 'Today', bets: 'My Bets', picks: 'Picks', wire: 'Scores', arena: 'Game Room', news: 'News'};
  for (const t of tabs) {
    if (await p.$(`nav [data-tab="${t}"]`)) await p.click(`nav [data-tab="${t}"]`); else { await p.click('nav [data-tab="bets"]'); await p.waitForTimeout(400); await p.click(`[data-act="tab"][data-tab="${t}"]`); }
    await p.evaluate(() => window.scrollTo(0, 0));
    const chips = await p.$$eval('.stm button', a => a.map(x => x.innerText.trim()));
    await scan((label[t] || t) + (chips[0] ? ' › ' + chips[0] : ''));
    for (let i = 1; i < chips.length; i++) {
      const bt = await p.$$('.stm button');
      /* v1443: Game Room hides the CFP, NFL and March Madness chips (they open from Brackets); click hidden chips in the page so their chapters are still checked */
      if (await bt[i].evaluate(x => x.offsetParent === null)) await bt[i].evaluate(x => x.click()); else await bt[i].click();
      await p.evaluate(() => window.scrollTo(0, 0));
      await scan((label[t] || t) + ' › ' + chips[i]);
    }
  }
  [...new Set(probs)].forEach(x => console.log('PROBLEM ' + dev + ' · ' + x));
  console.log(dev + ' tab sweep: ' + tabs.length + ' tabs, ' + (probs.length ? probs.length + ' problems' : 'no problems'));
  await b.close();
})().catch(e => { console.log('PROBLEM tab sweep could not run: ' + e.message.slice(0, 160)); process.exit(1); });
