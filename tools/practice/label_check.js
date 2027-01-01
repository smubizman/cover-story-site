// Big-event label check (Scott OK Fri Jan 1 2027 3:44 PM, after the Dec 30 Home cleanup hid the CFP and bowl labels for two days):
// every game row that got an event label (class evg, added with its .evl label) must show that label on screen.
// Returns one line per row whose label exists but is hidden. Runs inside the page.
function labelCheck(where) {
  const out = [], vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity !== 0; };
  document.querySelectorAll('#story .stcard.on .evg').forEach(row => {
    if (!vis(row)) return;
    const l = row.querySelector(':scope > .evl') || row.querySelector('.evl');
    if (!l) { out.push(where + ': big game has no event label: ' + row.innerText.replace(/\s+/g, ' ').trim().slice(0, 50)); return; }
    if (!vis(l)) out.push(where + ': event label hidden: "' + l.textContent.trim().slice(0, 60) + '"');
  });
  return out;
}
module.exports = labelCheck;
