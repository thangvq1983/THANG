import json, re, os, datetime as dt, numpy as np
d=json.load(open('/tmp/claude-0/ann/articles.json'))
perps={f[:-4] for f in os.listdir('/tmp/claude-0/hot/k')}
first={}
for s in perps:
    a=np.load(f'/tmp/claude-0/hot/k/{s}.npy',mmap_mode='r')
    if len(a): first[s]=(int(a[0,0]),int(a[-1,0]))
def perp_of(tk,t):
    for p in (tk,'1000'+tk,'1000000'+tk,'1M'+tk,'10000'+tk):
        s=p+'USDT'
        if s in first and first[s][0]<=t-86400_000 and first[s][1]>=t+86400_000: return s
    return None
ev=[]
for x in d['48']:
    T=x['title']; t=x['t']
    if t<1704067200000: continue
    if re.match(r'^Binance Will List ',T): typ='NIEM_YET_SPOT'
    elif re.match(r'^Binance Will Add .* on Earn',T): typ='THEM_EARN'
    elif 'HODLer Airdrops' in T: typ='HODLER'
    elif 'Launchpool' in T and 'Introducing' in T: typ='LAUNCHPOOL'
    elif re.search(r'Binance Alpha',T): typ='ALPHA'
    else: continue
    for tk in re.findall(r'\(([A-Z0-9]{2,15})\)',T):
        s=perp_of(tk,t)
        if s: ev.append({'t':t,'typ':typ,'sym':s,'title':T})
for x in d['161']:
    T=x['title']; t=x['t']
    if t<1704067200000: continue
    m=re.match(r'^Binance Will Delist (.+?) on \d{4}-\d\d-\d\d',T)
    if m:
        for tk in re.split(r',\s*|\s*&\s*|\s+and\s+',m.group(1)):
            tk=tk.strip().upper()
            s=perp_of(tk,t)
            if s: ev.append({'t':t,'typ':'HUY_SPOT','sym':s,'title':T})
    m=re.match(r'^Binance Futures Will Delist',T)
    if m:
        for tk in re.findall(r'([A-Z0-9]{2,20})USDT',T):
            s=tk+'USDT'
            if s in first and first[s][0]<=t-86400_000: ev.append({'t':t,'typ':'HUY_FUTURES','sym':s,'title':T})
json.dump(ev,open('/tmp/claude-0/ann/events.json','w'),ensure_ascii=False)
import collections; print(collections.Counter(e['typ'] for e in ev))
for e in ev[:8]: print(dt.datetime.fromtimestamp(e['t']/1000,dt.timezone.utc),e['typ'],e['sym'],e['title'][:70])
