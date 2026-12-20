"""Build a private daily NEPSE research snapshot. Python 3.11+, standard library."""
from pathlib import Path
from datetime import datetime,date
from zoneinfo import ZoneInfo
from urllib.request import urlopen
import re,json,csv,io,zipfile,hashlib,math,sys
ROOT=Path(__file__).resolve().parent
NPT=ZoneInfo('Asia/Kathmandu')
BASE='https://raw.githubusercontent.com/Shubhamnpk/yonepse/main/data/'
def read(url,cap=24000000):
    with urlopen(url,timeout=40) as r:
        if r.status!=200: raise ValueError('Source unavailable')
        b=r.read(cap+1)
        if len(b)>cap: raise ValueError('Unexpected source size')
        return b
def getfiles():
    rev=json.loads(read('https://api.github.com/repos/binayabaral/nepal-market-data/commits/main'))['sha']
    if not re.fullmatch('[a-f0-9]{40}',rev):raise ValueError('Invalid commit')
    return rev,read('https://codeload.github.com/binayabaral/nepal-market-data/zip/'+rev),read(BASE+'nepse_data.json'),read(BASE+'company/financials.json')
def clean(v):
    try:
        a=float(v)
        return a if math.isfinite(a) else None
    except (ValueError,TypeError):return None
def day(t):return date.fromisoformat(t).isoformat()
def instant():return datetime.now(NPT).isoformat(timespec='seconds')
def report(company,end):
    choices=[]
    for v in company.get('reports',[]):
        docs=[e['submitted_date'] for e in v.get('documents') or [] if e.get('submitted_date') and e['submitted_date']<=end]
        if not docs:continue
        choices.append(dict(fy=v.get('fy_nepali') or v.get('fy'),period=v.get('quarter') or v.get('type'),filed=max(docs),
           eps=clean(v.get('eps')),book=clean(v.get('net_worth_per_share')),pe=clean(v.get('pe')),profit=clean(v.get('profit'))))
    return max(choices,key=lambda c:c['filed']) if choices else None
def snapshot(rev,archive,qb,fb):
    z=zipfile.ZipFile(io.BytesIO(archive))
    if sum(x.file_size for x in z.infolist())>200000000:raise ValueError('Archive too large')
    prefix='nepal-market-data-'+rev+'/data/'
    def table(path):
        return csv.DictReader(io.TextIOWrapper(z.open(prefix+path+'.csv'),encoding='utf-8-sig'))
    index={day(r['published_date']):float(r['close']) for r in table('nepse/NEPSE_INDEX') if float(r['close'])>0}
    cal=sorted(index)
    end=cal[-1]
    if end>instant()[:10]:raise ValueError('Future session')
    ranks={v:i for i,v in enumerate(cal)}
    quotes={r['symbol']:r for r in json.loads(qb) if r.get('symbol')}
    funds={r['symbol']:r for r in json.loads(fb)}
    firms={};audit=dict(excluded_rows=0,conflicts=0,matched=0,quoted=0,observations=0)
    for n in table('reference/nepse-symbols'):
        if n['status']!='listed' or n['instrument_type']!='ordinary':continue
        s=n['symbol']
        if not re.fullmatch(r'[A-Za-z0-9-]{1,18}',s) or s in firms:raise ValueError('Bad symbol')
        rows={}; seen=set()
        series=list(table('nepse/'+s))
        backfill=max((r['published_date'] for r in series),default='') < cal[-360]
        for r in series:
            dt=r['published_date']
            if dt not in ranks or (not backfill and ranks[dt]<len(cal)-360):continue
            if dt in seen:
                rows.pop(dt,None);audit['conflicts']+=1;continue
            seen.add(dt)
            o,h,l,c,v,t,m=map(clean,[r[k] for k in ['open','high','low','close','traded_quantity','traded_amount','per_change']])
            if None in (o,h,l,c,v,t,m) or min(o,h,l,c,v,t)<=0 or not (l<=o<=h and l<=c<=h):
                audit['excluded_rows']+=1;continue
            rows[dt]=[ranks[dt],o,h,l,c,int(v),round(t,2),m]
        data=[rows[k] for k in sorted(rows)[-360:]]
        quote=quotes.get(s,{})
        qstamp=(quote.get('last_updated') or '')[:19]
        qt=clean(quote.get('ltp'))
        if not qt or qt<0 or not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d\d:\d\d:\d\d',qstamp) or qstamp[:10]>instant()[:10]:
            qt=qstamp=None
        if end in rows:
            audit['quoted']+=1
            if qt and qstamp[:10]==end and abs(qt-rows[end][4])<=.005:audit['matched']+=1
        audit['observations']+=len(data)
        firms[s]=dict(name=n['name'],sector=n['sector'] or n['source_category'] or 'Unclassified',rows=data,
           quote=[qt,qstamp],report=report(funds.get(s,{}),end))
    if len(firms)<200 or audit['quoted']<180 or len(cal)<250:raise ValueError('Insufficient market coverage')
    return dict(end=end,built=instant(),rev=rev,hashes=[hashlib.sha256(b).hexdigest() for b in (archive,qb,fb)],
       cal=cal,index=[index[i] for i in cal],firms=firms,audit=audit)
def save(data):
    fn=ROOT/'market.json'
    if fn.exists() and json.loads(fn.read_text())['end']>data['end']:raise ValueError('Older session rejected')
    temp=fn.with_suffix('.part')
    temp.write_text(json.dumps(data,separators=(',',':'),allow_nan=False))
    temp.replace(fn)
    print(data['end'],len(data['firms']),data['audit'])
if __name__=='__main__':
    if len(sys.argv)>1:
        p=Path(sys.argv[1])
        source=(json.loads((p/'latestcommit').read_text())['sha'],*((p/n).read_bytes() for n in ('market.zip','stocksnow','fundnow')))
    else:source=getfiles()
    save(snapshot(*source))
