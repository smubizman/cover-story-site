"""Futures board data for Game Room (v1448, Scott OK Thu Dec 24 2026 2:00 AM).
Usage: python3 tools/make_futures.py RAW.json [RAW2.json ...] [--experts EXPERTS.json] [--old PREV.json] [--out OUT.json]
  RAW = prices from tools/odds_futures.py and tools/kalshi_awards.py merged; PREV = last saved board (keeps Cover Story's
  tickets and settled results); default old/out = futures.json at the site root.
Writes futures.json at the site root: each market's teams with price, fair chance (bookmaker cut
removed), Cover Story's chance where we have a model (NFL: simulate the projected bracket with the
same ratings the NFL bracket uses), and Cover Story's own play-money futures tickets (kept across runs).
Never prints or stores API keys."""
import json, math, random, re, sys, os, datetime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
args = sys.argv[1:]
def opt(name):
    if name in args:
        i = args.index(name); v = args[i+1]; del args[i:i+2]; return v
    return None
OUT = opt('--out') or os.path.join(ROOT, 'futures.json')
OLD = opt('--old') or OUT
EXPF = opt('--experts')
raw = {}
for a in args: raw.update(json.load(open(a)))
def unwrap(d):
    while isinstance(d, dict) and ('json' in d or 'data' in d) and 'markets' not in d:
        d = d.get('json', d.get('data'))
    return d
old = unwrap(json.load(open(OLD))) if os.path.exists(OLD) else {}
old = old if isinstance(old, dict) else {}
now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

def implied(p): return 100/(p+100) if p > 0 else -p/(-p+100)

# NFL model: same numbers the app's NFL bracket uses
src = open(os.path.join(ROOT, 'app.js')).read()
NFP = json.loads(re.search(r'NFP=(\{.*?\});', src).group(1)) if re.search(r'NFP=(\{.*?\});', src) else None
def phi(x): return 0.5*(1+math.erf(x/math.sqrt(2)))
def nfl_sim(n=40000):
    T, S = NFP['teams'], NFP['seeds']
    def p(a, b, neutral=False):
        h = 0 if neutral else (NFP['hfa'] if T[a]['seed'] < T[b]['seed'] else -NFP['hfa'] if T[a]['seed'] > T[b]['seed'] else 0)
        return phi((T[a]['r']-T[b]['r']+h)/NFP['sigma'])
    def g(a, b, neutral=False): return a if random.random() < p(a, b, neutral) else b
    wins = {}
    random.seed(7)
    for _ in range(n):
        champs = []
        for cf in 'AN':
            s = S[cf]
            w = [g(s[1], s[6]), g(s[2], s[5]), g(s[3], s[4])]
            w.sort(key=lambda t: T[t]['seed'])
            d = [g(s[0], w[2]), g(w[0], w[1])]
            d.sort(key=lambda t: T[t]['seed'])
            champs.append(g(d[0], d[1]))
        c = g(champs[0], champs[1], True)
        wins[c] = wins.get(c, 0)+1
    return {k: v/n for k, v in wins.items()}

def abbr_for(name):
    if not NFP: return None
    for a, t in NFP['teams'].items():
        if name.endswith(' '+t['n']) or name == t['n']: return a
    return None

mk = {}
for sp, m in raw.items():
    rows = [r for r in m['rows'] if r['p'] is not None]
    tot = sum(implied(r['p']) for r in rows) or 1
    R = []
    for r in rows:
        x = {'n': r['n'], 'p': int(r['p']), 'fair': round(implied(r['p'])/tot, 4)}
        if sp == 'nfl':
            a = abbr_for(r['n'])
            if a: x['a'] = a; x['c'] = NFP['teams'][a]['c']
        R.append(x)
    R.sort(key=lambda x: -x['fair'])
    mk[sp] = {'title': m['title'], 'book': m['book'], 'ends': m['ends'], 'cut': round(tot-1, 3), 'rows': R}

for sp, m in (old.get('markets') or {}).items():
    if sp not in mk and m.get('rows'): mk[sp] = m  # a source missed this run: keep yesterday's prices
if 'nfl' in mk and NFP:
    sim = nfl_sim()
    for x in mk['nfl']['rows']:
        x['cs'] = round(sim.get(x.get('a', ''), 0.0), 4)

# Cover Story's tickets: keep old ones; NFL picks once, $100 on the two teams our sim likes most above the fair price
cs = old.get('cs', [])
if 'nfl' in mk and not any(t['sp'] == 'nfl' for t in cs):
    ed = [x for x in mk['nfl']['rows'] if x.get('cs', 0) >= 0.05 and x['cs'] > x['fair']*1.15]
    ed.sort(key=lambda x: -(x['cs']-x['fair']))
    for x in ed[:2]:
        cs.append({'id': 'cs-nfl-'+x.get('a', x['n']), 'sp': 'nfl', 'n': x['n'], 'p': x['p'], 'f': x['fair'], 'amt': 100, 'at': now})

# Awards: Cover Story has no model, so it backs the expert consensus pick ($100), labeled as such (Scott OK Dec 24 2:05 AM)
EXP = json.load(open(EXPF)) if EXPF else {}
for sp, e in EXP.items():
    if sp in mk and not any(t['sp'] == sp for t in cs):
        r = next((x for x in mk[sp]['rows'] if x['n'] == e['n']), None)
        if r: cs.append({'id': 'cs-'+sp, 'sp': sp, 'n': r['n'], 'p': r['p'], 'f': r['fair'], 'amt': 100, 'at': now, 'why': e['why']})
for sp, e in EXP.items():
    if sp in mk: mk[sp]['why'] = e['why']
for t in cs: t['usd'] = t['amt']  # the website data builder drops fields named "amt"
out = {'at': now, 'markets': mk, 'cs': cs, 'won': old.get('won', {}),
       'note': 'Prices from ' + ', '.join(sorted(set(m['book'] for m in mk.values()))) + '. Fair chance removes the bookmaker cut.'}
json.dump(out, open(OUT, 'w'), separators=(',', ':'))
print('markets', {k: len(v['rows']) for k, v in mk.items()}, 'cs tickets', [(t['n'], t['p']) for t in cs])
if 'nfl' in mk:
    print('nfl', [(x['n'], x['p'], x['fair'], x.get('cs')) for x in mk['nfl']['rows'][:8]])
