"""Freeze timestamped company disclosures for a single paper-research snapshot."""
import json
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
try:
    from . import fund
except ImportError:
    import fund

HERE = Path(__file__).resolve().parent
MARKET = HERE.parent / 'desk' / 'market.json'
NPT = fund.NPT
PIN = '2cb294a3f2b4911b97d0d0bf98ec294d49eb2f03'
FILES = {'disclosure':'notify/disclosures.json','exchange':'notify/exchange_messages.json',
         'financials':'company/financials.json'}
LABELS = [
    ('Price adjustment', r'price adjust|adjusted price|मूल्य समायोजन'),
    ('Trading status', r'suspend|suspension|resume|resumption|trading halt|रोक्का|फुकुवा'),
    ('Merger or acquisition', r'merger|acquisit|गाभ्ने|प्राप्ति'),
    ('Listing', r'listing|सूचीक'),
    ('Rights shares', r'rights? share|हकप्रद'),
    ('Book closure', r'book clos|बुक क्लोज'),
    ('Dividend or bonus', r'dividend|devidend|bonus|लाभांश|लाभाँश|बोनस'),
    ('General meeting', r'agm\b|sgm\b|general meeting|साधारण सभा'),
    ('Financial report', r'quarter|financial|annual report|वित्तीय'),
    ('Governance', r'appointment|resign|director|chairman|audit|संचालक|राजिनामा|नियुक्त'),
    ('Share transfer', r'lock[ -]?in|sale of share|share selling|conversion|बिक्री'),
]

def stamp(s):
    if not isinstance(s,str) or not re.match(r'^\d{4}-\d\d-\d\d[T ]\d\d:\d\d', s):
        raise ValueError('Publication time required')
    dt = datetime.fromisoformat(s.replace('Z','+00:00'))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=NPT)
    return dt.astimezone(NPT)

def link(row, fallback, published):
    for doc in [row]+(row.get('documents') or []):
        if 'submittedDate' in doc and (not fund.day(doc['submittedDate']) or
                                       fund.day(doc['submittedDate'])>published.date()):
            continue
        url=doc.get('fileUrl') or ''
        if url.startswith('https://www.nepalstock.com.np/api/nots/security/fetchFiles?') and not re.search(r'[\s<>"\x00-\x1f]',url):
            return url
    return fallback

def build(m, data, observed, base):
    cutoff = stamp(m['built'])
    seen = stamp(observed)
    if seen > cutoff or cutoff.date().isoformat()!=m['end'] or m['end']!=m['cal'][-1]:
        raise ValueError('Source and market dates do not support this snapshot')
    firms = {s:dict(events=[],adjustment=False,fund=None) for s in m['firms']}
    accepted, counts = [], Counter()
    used = set()
    for kind in ('exchange','disclosure'):
        for row in data[kind]:
            symbol, ident = row.get('symbol'), row.get('id')
            title=' '.join((row.get('title') or '').split())
            if symbol not in firms or not title or type(ident) is not int or (kind,ident) in used:
                continue
            try:
                published=stamp(row.get('publishedAt'))
            except ValueError:
                continue
            if published>seen:
                continue
            used.add((kind,ident))
            if kind=='exchange':
                accepted.append(row)
            if published<cutoff-timedelta(days=30):
                continue
            category=next((label for label,pattern in LABELS if re.search(pattern,title,re.I)),'Other notice')
            firms[symbol]['events'].append(dict(id=ident,kind=kind,date=published.date().isoformat(),
                published=published.isoformat(),category=category,title=title,
                url=link(row,base+FILES[kind],published)))
            if category=='Price adjustment':
                firms[symbol]['adjustment']=True
            counts[kind]+=1
    profiles=fund.build(m,data['financials'],accepted,{'records':[]},cutoff)['firms']
    for s,x in firms.items():
        x['events'].sort(key=lambda a:(stamp(a['published']),a['id']), reverse=True)
        x['fund']={k:v for k,v in profiles[s].items() if k!='actions'}
    coverage=dict(symbols=len(firms),events=sum(counts.values()),disclosures=counts['disclosure'],
                  exchange=counts['exchange'],withEvents=sum(bool(f['events']) for f in firms.values()),
                  adjustments=sum(f['adjustment'] for f in firms.values()),
                  scored=sum(f['fund']['score'] is not None for f in firms.values()))
    return dict(asof=m['end'],cutoff=cutoff.isoformat(),observed=seen.isoformat(),
                coverage=coverage,firms=firms)

def main():
    tape=MARKET.read_bytes()
    m=json.loads(tape)
    cutoff=stamp(m['built'])
    if m['built']=='2026-12-18T16:40:30+05:45':
        rev,observed=PIN,'2026-12-18T10:20:18Z'
    else:
        until=cutoff.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        r=json.loads(fund.fetch('https://api.github.com/repos/Shubhamnpk/yonepse/commits?until='+until+'&per_page=1'))[0]
        rev,observed=r['sha'],r['commit']['committer']['date']
    base=fund.BASE+rev+'/data/'
    raw={k:fund.fetch(base+f) for k,f in FILES.items()}
    hashes={FILES[k]:sha256(b).hexdigest() for k,b in raw.items()}
    if hashes[FILES['financials']] != m['hashes'][2]:
        raise ValueError('Financial data does not match market snapshot')
    result=build(m,{k:json.loads(b) for k,b in raw.items()},observed,base)
    result['source']=dict(base=base,commit=rev,sha256=hashes,market_sha256=sha256(tape).hexdigest())
    (HERE/'v6context.json').write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n', encoding='utf-8')
    print(result['coverage'])

if __name__=='__main__':
    main()
