"""NEPSE-only dated fundamental comparisons. No network activity on import."""
import json, re, math
from collections import defaultdict, Counter
from pathlib import Path
from datetime import datetime, date, timezone, timedelta
from hashlib import sha256
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
MARKET = HERE / 'vintage.json'
PIN = '90985e18d16ec77fac77ea7fd9b293d28ca95685'
BASE = 'https://raw.githubusercontent.com/Shubhamnpk/yonepse/'
FILES = ('company/financials.json','notify/exchange_messages.json','dividend/history.json')
Q = {'First Quarter':1,'Second Quarter':2,'Third Quarter':3,'Fourth Quarter':4}
NPT = timezone(timedelta(hours=5, minutes=45))

def fetch(url):
    with urlopen(url, timeout=15) as response:
        return response.read()

def day(s):
    try:
        return date.fromisoformat(s)
    except (TypeError, ValueError):
        return None

def valid(x):
    return type(x) in (float, int) and math.isfinite(x)

def releases(data, cutoff):
    for firm in data:
        for r in firm['reports']:
            if r.get('type') != 'Quarterly Report' or r.get('quarter') not in Q:
                continue
            dates = [day(d.get('submitted_date')) for d in r.get('documents') or []]
            fy = r.get('fy_nepali') or ''
            if not dates or not all(dates) or max(dates) >= cutoff or not re.fullmatch(r'\d{4}-\d{4}',fy):
                continue
            yield firm['symbol'], fy+' Q'+str(Q[r['quarter']]), max(dates), r

def actions(messages, cutoff, universe):
    events = defaultdict(list)
    for m in messages:
        symbol = m.get('symbol')
        if symbol not in universe or 'adjust' not in (m.get('title') or '').lower():
            continue
        try:
            t = datetime.fromisoformat(m['publishedAt'])
        except (KeyError, TypeError, ValueError):
            continue
        if not t.tzinfo:
            t = t.replace(tzinfo=NPT)
        if t > cutoff:
            continue
        p = re.findall(r'(?i)Rs[. ]*([\d,]+(?:\.\d+)?)',m.get('body') or '')
        nums = [float(x.replace(',','')) for x in p if x.replace(',','').replace('.','').isdigit()]
        events[symbol].append(dict(id=m.get('id'), date=t.astimezone(NPT).date().isoformat(),
                                   published=t.isoformat(), reference=nums[0] if nums else None,
                                   prior=nums[1] if len(nums)==2 else None))
    return events

def percentile(xs, x):
    return 100*(sum(v<x for v in xs)+(xs.count(x)-1)/2)/(len(xs)-1)

def screen(f, dates, filed, r, notices):
    eps, book, profit = r.get('eps'), r.get('net_worth_per_share'), r.get('profit')
    if (day(dates[-1])-filed).days > 120:
        return 'Filing older than 120 days'
    if not valid(eps) or not valid(book) or book<=0 or abs(eps/book)>1 or (valid(profit) and eps*profit<0):
        return 'Missing or inconsistent financials'
    bars = f['rows']
    if not bars or bars[-1][0]!=len(dates)-1 or bars[-1][5]<=0 or bars[-1][4]<=0:
        return 'No current trade'
    if any(a['date'] >= filed.isoformat() for a in notices):
        return 'Adjustment notice since filing'
    if dates[bars[0][0]] > filed.isoformat():
        return 'Incomplete price history'
    for prev, cur in zip(bars,bars[1:]):
        if dates[cur[0]] < filed.isoformat():
            continue
        if cur[0] != prev[0]+1 or not valid(cur[7]) or prev[4]<=0:
            return 'Missing sessions or reference'
        if abs(100*(cur[4]/prev[4]-1)-cur[7])>.020000001:
            return 'Price reference break'
    return None

def build(m, data, messages, div, cutoff):
    end = day(m['end'])
    if end!=cutoff.astimezone(NPT).date() or m['cal'][-1]!=m['end']:
        raise ValueError('Snapshot and cutoff dates must match')
    records = defaultdict(list)
    for s,p,d,r in releases(data,end):
        if s in m['firms']:
            records[s].append((p,d,r))
    notices = actions(messages, cutoff, m['firms'])
    firms, groups = {}, defaultdict(list)
    for s, f in m['firms'].items():
        x = firms[s] = dict(score=None,date=None,period=None,peers=0,metrics={},actions=notices[s],
                            reason='No dated quarterly filing')
        if not records[s]:
            continue
        p,d,r = max(records[s],key=lambda a:a[:2])
        x.update(date=d.isoformat(),period=p)
        x['reason'] = screen(f,m['cal'],d,r,x['actions'])
        if sum(a==p and b==d for a,b,_ in records[s])>1:
            x['reason']='Ambiguous filing'
        if x['reason']:
            continue
        eps, book, close = r['eps'],r['net_worth_per_share'],f['rows'][-1][4]
        x['metrics'] = {'EPS (NPR)':eps,'Book/share (NPR)':book,'EPS/book (%)':round(100*eps/book,2),
                        'Price/book':round(close/book,2)}
        groups[(f['sector'],p)].append((x,eps/book,book/close))
    for group in groups.values():
        a,b = [v[1] for v in group],[v[2] for v in group]
        for x,q,v in group:
            x['peers']=len(group)
            if len(group)<5:
                x['reason']='Fewer than five comparable firms'
            else:
                x['score']=round((percentile(a,q)+percentile(b,v))/2,1)
    stamps = [d.isoformat() for rows in records.values() for _,d,_ in rows]
    divrows = [r for r in div['records'] if day(r[4]) and day(r[4])<end and div['symbols'][r[0]] in firms]
    coverage = dict(scored=sum(x['score'] is not None for x in firms.values()),symbols=len(firms),
                    filings=len(stamps), first=min(stamps,default=None),last=max(stamps,default=None),
                    adjustments=sum(map(len,notices.values())), dividendAnnouncements=len(divrows),
                    datedBookClosures=sum(bool(day(r[5])) and day(r[5])<end for r in divrows),
                    exclusions=Counter(x['reason'] for x in firms.values() if x['reason']))
    return dict(asof=m['end'],cutoff=cutoff.isoformat(),firms=firms,coverage=coverage)

def main():
    tape=MARKET.read_bytes()
    m=json.loads(tape)
    cutoff=datetime.fromisoformat(m['built']).astimezone(NPT)
    commit, observed=PIN,'2026-12-17T04:25:11Z'
    if m['end']!='2026-12-17':
        until=cutoff.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        rev=json.loads(fetch('https://api.github.com/repos/Shubhamnpk/yonepse/commits?path=data/company/financials.json&until='+until+'&per_page=1'))[0]
        commit,observed=rev['sha'],rev['commit']['committer']['date']
    if datetime.fromisoformat(observed.replace('Z','+00:00')) > cutoff:
        raise ValueError('Source published after cutoff')
    root=BASE+commit+'/data/'
    raw=[fetch(root+path) for path in FILES]
    hashes={path:sha256(b).hexdigest() for path,b in zip(FILES,raw)}
    if hashes[FILES[0]] != m['hashes'][2]:
        raise ValueError('Financial snapshot mismatch')
    output=build(m,*(json.loads(b) for b in raw),cutoff)
    output['source']=dict(base=root,commitTime=observed,sha256=hashes,market_sha256=sha256(tape).hexdigest())
    (HERE/'fund.json').write_text(json.dumps(output,separators=(',',':'),allow_nan=False)+'\n')
    print(output['coverage'])

if __name__=='__main__':
    main()
