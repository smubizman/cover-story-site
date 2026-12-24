// Cover Story "don't break" check: opens the site on a phone and confirms every item in
// tools/dont_break.json is still on screen. Prints one line per item ("OK" or "MISSING").
// Usage: node tools/guard.js <site_dir> [list.json]   (exit code 1 if anything is missing)
// Added Sun Dec 6 2026 (Scott OK) after changes kept undoing earlier fixes.
const {chromium, devices} = require('playwright');
const path = require('path'), fs = require('fs');
const dir = path.resolve(process.argv[2] || '.');
const list = JSON.parse(fs.readFileSync(process.argv[3] || path.join(__dirname, 'dont_break.json'), 'utf8')).items;
(async () => {
  const b = await chromium.launch();
  const c = await b.newContext({...devices['iPhone 13'], deviceScaleFactor: 1, timezoneId: 'America/Chicago'});
  const p = await c.newPage(), errs = [];
  p.on('pageerror', e => errs.push(e.message.slice(0, 160)));
  await p.addInitScript(() => { try { localStorage.setItem('cs-tour-v1', '1'); } catch (e) {} });
  await p.addInitScript(() => { try { new MutationObserver(()=>{document.querySelectorAll('.ov').forEach(o=>{if(o.querySelector('.rv'))o.remove()})}).observe(document,{subtree:true,childList:true}); } catch (e) {} });
  await p.route('https://site.test/**', r => {
    let u = new URL(r.request().url()).pathname; if (u === '/') u = '/index.html';
    const f = path.join(dir, u); if (!fs.existsSync(f)) return r.fulfill({status: 404, body: ''});
    const ct = u.endsWith('.js') ? 'application/javascript' : u.endsWith('.css') ? 'text/css' : u.endsWith('.json') ? 'application/json' : u.endsWith('.png') ? 'image/png' : 'text/html; charset=utf-8';
    r.fulfill({contentType: ct, body: fs.readFileSync(f)});
  });
  await p.route(/espn\.com/, r => r.fulfill({status: 503, body: ''}));
  await p.goto('https://site.test/'); await p.waitForTimeout(4000);
  const go = async page => {
    if (!page) return;
    const [tab, chip] = page.split('|');
    await p.evaluate(t => { /* v1427: a page that left the bar (Picks) is reached by any tab link, e.g. Cover Story's picks on My Bets */ const q = `nav [data-tab="${t}"]`; let x = document.querySelector(q) || document.querySelector(`[data-act="tab"][data-tab="${t}"]`); if (!x) { const b = document.querySelector('nav [data-tab="bets"]') || document.querySelector('nav [data-tab="today"]'); if (b) b.click(); x = document.querySelector(`[data-act="tab"][data-tab="${t}"]`); } x.click(); }, tab); await p.waitForTimeout(500);
    if (chip) {
      const ok = await p.evaluate(ch => { const all = [...document.querySelectorAll('.stm button')], x = all.find(b => b.offsetParent && b.innerText.trim() === ch) || all.find(b => b.textContent.trim() === ch); /* v1443: CFP, NFL and March Madness chips are hidden in Game Room (opened from Brackets) */ if (x) x.click(); return !!x; }, chip);
      if (!ok) throw new Error('no "' + chip + '" button');
      await p.waitForTimeout(500);
    }
  };
  let bad = 0;
  const APP = fs.readFileSync(path.join(dir, 'app.js'), 'utf8');
  for (const it of list) {
    let res;
    if (it.code) { res = new RegExp(it.code).test(it.file ? fs.readFileSync(path.join(dir, it.file), 'utf8') : APP) ? 'OK' : 'MISSING (rule no longer in app.js)'; if (res !== 'OK') bad++; console.log((res === 'OK' ? 'OK      ' : 'MISSING ') + it.name + (res === 'OK' ? '' : '  ' + res.slice(8))); continue; }
    try {
      await go(it.page);
      res = await p.evaluate(({sel, text, min, absent, optional}) => {
        const els = [...document.querySelectorAll(sel)].filter(e => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden');
        const rx = text ? new RegExp(text) : null;
        const hits = rx ? els.filter(e => rx.test(e.innerText.trim())) : els;
        if (absent) return hits.length ? 'MISSING (should be gone but ' + hits.length + ' still showing)' : 'OK';
        if (optional && !hits.length) return 'OK';
        return hits.length >= (min || 1) ? 'OK' : 'MISSING (' + hits.length + ' found)';
      }, it);
    } catch (e) { res = 'MISSING (' + e.message.slice(0, 60) + ')'; }
    if (res !== 'OK') bad++;
    console.log((res === 'OK' ? 'OK      ' : 'MISSING ') + it.name + (res === 'OK' ? '' : '  ' + res.slice(8)));
  }
  console.log('guard: ' + (list.length - bad) + ' of ' + list.length + ' OK' + (errs.length ? ' | script errors: ' + errs.join('; ') : ''));
  await b.close(); process.exit(bad ? 1 : 0);
})().catch(e => { console.log('guard could not run: ' + e.message.slice(0, 160)); process.exit(2); });
