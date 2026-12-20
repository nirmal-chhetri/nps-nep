"""Independent scoring of the original issued estimates using exact index-session offsets.

Only records issued before the opening of the first target session count.
This audit uses no model training functions or replay portfolio state.
"""
from datetime import datetime, time
from zoneinfo import ZoneInfo
from collections import Counter, defaultdict
from math import floor, isfinite
from statistics import mean
import json
from pathlib import Path

NPT=ZoneInfo('Asia/Kathmandu')
HORIZONS=(3,5,10)

def cent(x):
    return (-1 if x<0 else 1)*floor(abs(x)*100*(1+2.220446049250313e-16)+.5)/100

def fee(amount):
    rate=next(r for cap,r in ((50000,.0036),(500000,.0033),(2e6,.0031),(1e7,.0027),(float('inf'),.0024)) if amount<=cap)
    return cent(max(10.,rate*amount)+.00015*amount+25)

def net_return(entry,exit_price):
    buy=cent(entry*1.002*10)
    sale=cent(exit_price*.998*10)
    tax=cent(max(0,sale-(buy/10)*10)*.1)
    cost=cent(buy+fee(buy))
    return cent(cent(sale-fee(sale)-tax)-cost)/cost

def outcome(rows,origin,last,h):
    end=origin+1+h
    if end>last:return 'pending',None
    for i in range(origin,end+1):
        row=rows.get(i)
        if row is None:return 'missing',None
        if not all(isfinite(v) for v in row) or min(row[1:7])<=0 or not (row[3]<=min(row[1],row[4])<=max(row[1],row[4])<=row[2]):return 'invalid',None
        if i>origin and abs((row[4]/rows[i-1][4]-1)*100-row[7])>.020000001:return 'interrupted',None
        if h and i in (origin+1,end) and (row[2]<=row[3] or row[5]<1000):return 'unavailable',None
    if h:return 'scored',net_return(rows[origin+1][1],rows[end][1])
    return 'scored',1+int(rows[end][4]>rows[origin][4])-int(rows[end][4]<rows[origin][4])

def evaluate(tape,records):
    dates=tape['cal']
    ranks={d:i for i,d in enumerate(dates)}
    prices={s:{r[0]:r for r in x['rows']} for s,x in tape['firms'].items()}
    verified=[]; seen=set(); excluded=Counter()
    for r in records:
        if r['origin'] in seen or r['version']!=1:
            excluded['revision']+=1
            continue
        seen.add(r['origin'])
        if not r['eligible'] or r['status']!='on_time':
            excluded['unverified_or_late']+=1
            continue
        j=ranks.get(r['origin'])
        if j is None:
            excluded['unknown_origin']+=1
            continue
        stamp=datetime.fromisoformat(r['issued_at'])
        if stamp.tzinfo is None or stamp>datetime.fromisoformat(r['deadline']) or stamp<datetime.fromisoformat(r['origin']+'T15:00:00+05:45') or (j+1<len(dates) and stamp>=datetime.fromisoformat(dates[j+1]+'T11:00:00+05:45')):
            excluded['timestamp']+=1
            continue
        verified.append((j,r))
    out={'accepted':len(verified),'excluded':dict(excluded),'scores':{}}
    for h in (0,*HORIZONS):
        status=Counter(); obs=defaultdict(list)
        for j,r in verified:
            for s,p in (r['series'] if h else r['experimental']).items():
                if h:p=p.get(str(h))
                if not p:continue
                key,y=outcome(prices.get(s,{}),j,len(dates)-1,h)
                status[key]+=1
                if y is None:continue
                if h:
                    obs[j].append({'brier':(p[0]-(y>0))**2,'mae':abs(p[1]-y),'positive':float(y>0),'mean':y})
                else:
                    obs[j].append({'brier':sum((a-(i==y))**2 for i,a in enumerate(p)),'accuracy':float(p.index(max(p))==y)})
        totals={k:mean(mean(row[k] for row in v) for v in obs.values()) for k in next(iter(obs.values()))[0]} if obs else {}
        out['scores'][str(h) if h else 'direction']={'dates':len(obs),'issued':sum(status.values()),'status':dict(status),'pending':status['pending'],'scored':status['scored'],**totals}
    return out

if __name__=='__main__':
    import ledger
    tape=json.loads((Path(__file__).resolve().parents[1]/'desk'/'market.json').read_bytes())
    print(json.dumps(evaluate(tape,ledger.records()),indent=2))
