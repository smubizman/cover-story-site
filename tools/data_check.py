"""Cover Story daily data check: python3 tools/data_check.py data.json
Prints one line per problem (nothing = all good). Read-only."""
import json,sys,re
from datetime import datetime,timezone,timedelta
d=json.load(open(sys.argv[1]));P=[]
def J(x):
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
        if re.search(r'\block\b(?! (?:in|up|down|out|screen))|sure thing|parlay',v,re.I) and not re.search(r'Drew Lock',v):P.append(f'banned wording at {p}: {v[:60]!r}')
walk(dash,'dash',chk);walk(d.get('picks',{}),'picks',chk)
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
b=d.get('built')
try:
    bt=datetime.fromisoformat(str(b).replace('Z','+00:00'))
    if bt<datetime.now(timezone.utc)-timedelta(hours=6):P.append(f'website data is {int((datetime.now(timezone.utc)-bt).total_seconds()//3600)} hours old')
except Exception:P.append('website data has no build time')
for p in P[:40]:print(p)
if len(P)>40:print(f'... and {len(P)-40} more')
