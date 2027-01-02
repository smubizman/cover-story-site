"""Cover Story daily data check: python3 tools/data_check.py data.json
Prints one line per problem (nothing = all good). Read-only."""
import json,sys,re
from datetime import datetime,timezone,timedelta
d=json.load(open(sys.argv[1]));P=[]
def J(x):
    if isinstance(x,dict) and isinstance(x.get('data'),dict) and all(k in('data','version','id','updatedAt') for k in x): x=x['data']
    if isinstance(x,dict) and isinstance(x.get('json'),dict):
        m=dict(x['json']);[m.setdefault(k,v) for k,v in x.items() if k not in('json','version','id')];return m
    return x or {}
dash=d.get('dash',{})
def walk(o,path,fn):
    if isinstance(o,dict):
        for k,v in o.items():fn(path+'.'+k,k,v);walk(v,path+'.'+k,fn)
    elif isinstance(o,list):
        for i,v in enumerate(o):walk(v,path+f'[{i}]',fn)
def chk(p,k,v):
    if k=='wl' and isinstance(v,str) and v.upper() not in('W','L','P',''):P.append(f'odd win/loss value {v!r} at {p}')
    if isinstance(v,str) and not re.search(r'(url|href|link|img|logo|src)$',k,re.I) and not v.startswith('http'):
        if re.search(r'\bundefined\b|\bNaN\b|\[object Object\]',v):P.append(f'broken text at {p}: {v[:60]!r}')
        if re.search(r'\block\b(?! (?:in|up|down|out|screen))|sure thing|parlay',v,re.I) and not re.search(r'Drew Lock',v) and not p.startswith('dash.stories'):P.append(f'banned wording at {p}: {v[:60]!r}')
walk(dash,'dash',chk);
# Dec 30: picks must be the per-sport records (the 8:03 AM publish put the Pick'em records there and Home lost today's games)
_pk=set(d.get('picks',{}))
if len(_pk&{'cbb','cfb','nba','nfl','nhl','soc'})<5 or any(k.startswith('ats_') for k in _pk):P.append('picks section is not the sport records (got %s): today\'s games and picks will be missing'%', '.join(sorted(_pk)[:4]))
walk(d.get('picks',{}),'picks',chk)
bs=J(dash.get('buyStrip'))
for i,c in enumerate(bs.get('live',[]) or []):
    for f in('sport','start'):
        if not c.get(f):P.append(f'Buy List card {i} missing {f}')
    for s in('away','home'):
        if not (c.get(s) or {}).get('abbr'):P.append(f'Buy List card {i} missing {s} team')
    try:
        st=datetime.fromisoformat(c['start'].replace('Z','+00:00'))
        if c.get('state')=='pre' and st<datetime.now(timezone.utc)-timedelta(hours=6) and not c.get('void'):P.append(f"Buy List card {i} ({c.get('away',{}).get('abbr')} @ {c.get('home',{}).get('abbr')}) still 'not started' 6+ hours after its start")
        if c.get('state')!='post' and st<datetime.now(timezone.utc)-timedelta(hours=14) and not c.get('void'):P.append(f"Buy List card {i} ({c.get('away',{}).get('abbr')} @ {c.get('home',{}).get('abbr')}) not graded 14+ hours after its start")
    except Exception:pass
# Jan 1 2027: newer cards name their route in the rules list ("cbb-v2") instead of a route field
# A169 (Dec 3): only the college football opener formula and the college hoops formula put picks on the Buy List
for i,c in enumerate(bs.get('live',[]) or []):
    try:st=int(str(c.get('stars') or 0))
    except Exception:st=0
    if st>=3 and not c.get('void') and not (re.match(r'(cfb-open|cbb)',str(c.get('route') or '')) or any(re.match(r'(cfb-open|cbb-v2)',str(r)) for r in (c.get('rules') or []))):P.append(f"Buy List card {i} ({c.get('pick','')[:40]}) has {st} stars but its route {c.get('route')!r} is not the CFB formula or cbb-v2 (rule A169)")
# morning schedule for your teams (Dec 3): must be fresh and hold today's games
mg=J(dash.get('myGames'))
try:
    at=datetime.fromisoformat(str(mg.get('at')).replace('Z','+00:00'))
    if at<datetime.now(timezone.utc)-timedelta(hours=30):P.append(f"your teams' schedule (dash/myGames) is {int((datetime.now(timezone.utc)-at).total_seconds()//3600)} hours old; the 6:20 AM step may have failed")
    if not mg.get('g'):P.append("your teams' schedule (dash/myGames) has no games")
except Exception:P.append("your teams' schedule (dash/myGames) is missing")
b=d.get('built')
try:
    bt=datetime.fromisoformat(str(b).replace('Z','+00:00'))
    if bt<datetime.now(timezone.utc)-timedelta(hours=6):P.append(f'website data is {int((datetime.now(timezone.utc)-bt).total_seconds()//3600)} hours old')
except Exception:P.append('website data has no build time')
# A230 (Jan 1 2027): a starred or formula Top Pick never carries bet "$0" (the app would read it as a fun pick)
for i,c in enumerate(bs.get('live',[]) or []):
    if not c.get('fun') and ((c.get('stars') or 0)>=1 or c.get('formula') is True) and str(c.get('bet') or '').strip() in ('','$0'):P.append(f"Buy List card {i} ({str(c.get('pick',''))[:40]}) is a Top Pick but has bet {c.get('bet')!r} (A230: write $100)")

for p in P[:40]:print(p)
if len(P)>40:print(f'... and {len(P)-40} more')
