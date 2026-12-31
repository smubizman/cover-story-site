// Repeat detector (Scott, Tue Dec 29 2026 9:27 AM: "Why do we keep having errors and things that are duplicative when I've
// asked you over and over to check everything?"). Runs inside the page. Looks at the open tab's top-level sections (plus the
// bankroll pill) and reports the same dollar amount, or the same sentence, shown in two separate places.
module.exports = function (tab) {
  const out = [], vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.display !== 'none' && s.visibility !== 'hidden'; };
  const root = document.querySelector('.stcard.on .stin') || document.querySelector('main'); if (!root) return out;
  const secs = [...root.children].filter(e => vis(e) && e.getBoundingClientRect().height > 20);
  const pill = document.getElementById('bankpill'), pillOn = pill && vis(pill);
  // Dec 30: the pill shows your bankroll rounded ($9.7K); compare it by its exact value, so Cover Story's $9,723 next to your $9,745 is not called a repeat
  let pillV = null; try { const k = window.paBook && window.paBook(); if (pillOn && k) pillV = Math.round(k.net != null ? k.net : k.bal); } catch (e) {}
  const money = {}, lines = {};
  const val = m => { const k = /K$/i.test(m); const n = parseFloat(m.replace(/[^0-9.]/g, '')); return Math.round((k ? n * 1000 : n) / 100) * 100; };
  secs.forEach((s, i) => {
    const t = s.innerText || '';
    (t.match(/\$\d{1,3}(?:,\d{3})+|\$\d+(?:\.\d)?K|\$\d{4,}/g) || []).forEach(m => { const v = val(m); if (v < 1000) return; (money[v] = money[v] || {s: new Set(), m}).s.add(i); });
    t.split('\n').map(x => x.trim()).filter(x => x.length >= 28 && !/^(Tap |All |See |Show |Notes and)/.test(x)).forEach(x => { (lines[x] = lines[x] || new Set()).add(i); });
  });
  if (pillV != null) { let hits = 0, ex = null; secs.forEach(s => { const t = s.innerText || ''; (t.match(/\$\d{1,3}(?:,\d{3})+|\$\d{4,}/g) || []).forEach(m => { if (Math.abs(+m.replace(/[^0-9]/g, '') - pillV) <= 1) { hits++; ex = m; } }); }); if (hits) out.push(tab + ': your bankroll (' + ex + ') shows in the pill and on the screen'); }
  for (const v in money) if (money[v].s.size > 1) out.push(tab + ': the same amount (' + money[v].m + ') shows in ' + money[v].s.size + ' places on one screen');
  for (const l in lines) if (lines[l].size > 1) out.push(tab + ': the same text shows twice: "' + l.slice(0, 70) + '"');
  return out;
};
