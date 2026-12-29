// Results audit (Scott, Tue Dec 29 2026 10:38-10:42 AM: Pick'em showed "Push" for JAX -3.5 in a 30-24 game; "you can't seem to
// solve any problems whatsoever until I point them out"). Runs inside the page. Every graded item the app shows (our picks,
// Play Along bets, Pick'em picks) is graded again here from the final score and its own line, with its own small math, and
// any result that disagrees is reported. The score comes from the app (csBetInfo); the side and line math here is separate.
module.exports = function () {
  const out = [];
  const parse = (lab, an, a, hn, h) => {
    const L = String(lab || '').replace(/^★\s*/, '').trim(), lw = L.toLowerCase();
    let side = null, best = 0;
    [['a', an], ['a', a], ['h', hn], ['h', h]].forEach(q => { const n = String(q[1] || '').toLowerCase(); if (n && lw.indexOf(n) === 0 && n.length > best) { best = n.length; side = q[0]; } });
    const m = /([+\-−])\s?(\d+(?:\.\d+)?)\s*(?:\(.*\))?$/.exec(L); let num = /\bPK\b/i.test(L) ? 0 : m ? (m[1] === '+' ? 1 : -1) * +m[2] : null;
    if (/\b(wins|ML|to win)\b/i.test(L)) num = null;
    return {side, num};
  };
  const grade = (sa, sh, side, num) => { const mg = side === 'h' ? sh - sa : sa - sh, c = num == null ? mg : mg + num; return c > 0 ? 'W' : c < 0 ? 'L' : 'P'; };
  const score = (sp, a, h, st) => { try { const f = window.csBetInfo(sp, a, h, st, a + ' +0', 'a'); return f && f.fin && f.sa != null ? f : null; } catch (e) { return null; } };
  // 1. our picks: the result chip against the final score
  try { (window.CSX && CSX.games ? CSX.games() : []).forEach(g => { const chip = String(g.res && g.res.chip || '').trim(); if (!/^(W|L)$/.test(chip) || !g.ats) return; const f = score(g.sp, g.a, g.h, g.start); if (!f) return; const p = parse(g.ats, g.an, g.a, g.hn, g.h); if (!p.side) return; const want = grade(f.sa, f.sh, p.side, p.num); if (want !== 'P' && want !== chip) out.push('our pick graded ' + chip + ' but the final score says ' + want + ': ' + g.ats + ' (' + g.a + ' ' + f.sa + ', ' + g.h + ' ' + f.sh + ')'); }); } catch (e) { out.push('results audit could not read our picks: ' + e.message); }
  // 2. Play Along bets
  try { const o = JSON.parse(localStorage.getItem('cs-pa-v1') || '{}'); Object.values(o.b || {}).forEach(b => { if (!b || !b.r || b.r === 'V') return; const q = String(b.id || '').split('|'); if (q.length < 4) return; const f = score(q[0], q[1], q[2], q.slice(3).join('|')); if (!f) return; const p = parse(b.lab, f.an, q[1], f.hn, q[2]); if (!p.side) return; const want = grade(f.sa, f.sh, p.side, p.num), got = {HW: 'W', HL: 'L'}[b.r] || b.r; if (want !== got) out.push('bet graded ' + b.r + ' but the final score says ' + want + ': ' + b.lab + ' (' + q[1] + ' ' + f.sa + ', ' + q[2] + ' ' + f.sh + ')'); }); } catch (e) { out.push('results audit could not read bets: ' + e.message); }
  // 3. Pick'em picks
  try { (window.csPkAudit ? window.csPkAudit() : []).forEach(x => { const d = x.d, r = x.r; if (!d || d.line == null) return; const km = /^ats_([a-z]+)_([^_]+)_([^_]+)_/.exec(String(d.key || '')); if (!km) return; const f = score(km[1], km[2], km[3], d.start); if (!f) return; const want = grade(f.sa, f.sh, d.mine === 'home' ? 'h' : 'a', +d.line); const got = r && r.res ? ({'½ W': 'W', '½ L': 'L', EVEN: 'P'}[r.res] || r.res) : ''; if (!got) out.push("Pick'em pick has no grade though the game is final: " + (d.game || d.key)); else if (got !== want) out.push("Pick'em pick graded " + r.res + ' but the final score says ' + want + ': ' + (d.game || d.key) + ' line ' + d.line); }); } catch (e) { out.push("results audit could not read Pick'em: " + e.message); }
  return out;
};
