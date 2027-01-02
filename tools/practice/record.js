// Records a "practice day" for tools/practice_day.js (Scott OK Fri Dec 25 2026 6:58 AM).
// Opens the site once with the real outside data (ESPN scores and schedules, GitHub files) and saves every
// answer, plus the site's data.json and the time it was recorded, into tools/practice/day/.
// Re-record only on purpose (a day with new tricky cases); the check replays this same day on every push.
// Usage: node tools/practice/record.js <site_dir> [day|day2]
const {chromium, devices} = require('playwright');
const path = require('path'), fs = require('fs');
const dir = path.resolve(process.argv[2] || '.'), out = path.join(__dirname, process.argv[3] || 'day');
(async () => {
  fs.mkdirSync(out, {recursive: true});
  const b = await chromium.launch(), c = await b.newContext({...devices['iPhone 13'], timezoneId: 'America/Chicago'});
  const R = {}, at = new Date().toISOString();
  await c.route('**/*', async r => {
    const q = r.request(), u = q.url();
    if (u.startsWith('https://site.test/')) { const f = path.join(dir, new URL(u).pathname.slice(1) || 'index.html'); return fs.existsSync(f) && fs.statSync(f).isFile() ? r.fulfill({path: f}) : r.fulfill({status: 404, body: ''}); }
    if (/supabase\.co/.test(u)) return r.fulfill({status: 200, contentType: 'application/json', body: '[]'});
    if (q.method() !== 'GET') return r.fulfill({status: 200, body: ''});
    try {
      const res = await fetch(u, {headers: {'user-agent': 'curl/8'}}), bd = Buffer.from(await res.arrayBuffer());
      const ct = res.headers.get('content-type') || 'application/octet-stream';
      if (res.status === 200 && /json|javascript|text|svg|image/.test(ct) && bd.length < 3e6) R[u] = {ct, b: bd.toString('base64')};
      return r.fulfill({status: res.status, body: bd, headers: {'content-type': ct, 'access-control-allow-origin': '*'}});
    } catch (e) { return r.fulfill({status: 502, body: ''}); }
  });
  const p = await c.newPage();
  await p.goto('https://site.test/index.html'); await p.waitForTimeout(10000);
  for (const t of ['wire', 'arena', 'news', 'bets', 'today']) { await p.evaluate(t => { const x = document.querySelector('nav [data-tab="' + t + '"]'); x && x.click(); }, t); await p.waitForTimeout(3500); }
  fs.copyFileSync(path.join(dir, 'data.json'), path.join(out, 'data.json'));
  fs.writeFileSync(path.join(out, 'responses.json'), JSON.stringify(R));
  fs.writeFileSync(path.join(out, 'when.json'), JSON.stringify({at}));
  console.log('recorded', Object.keys(R).length, 'answers at', at);
  await b.close();
})();
