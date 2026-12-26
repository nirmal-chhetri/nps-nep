"""First-issued paper forecasts. Score each model only against its own dated records."""
from datetime import datetime, time, date
from hashlib import sha256
from pathlib import Path
from statistics import mean
from math import ceil, isfinite
import json, tempfile, os
from .ledger import NPT
from .score import outcome, fee, cent

HERE = Path(__file__).resolve().parent
ROOT = HERE/'forward6'

def stamp(d, hour, minute=0):
    return datetime.combine(date.fromisoformat(d),time(hour,minute),NPT)

def encode(r):
    return json.dumps(r,sort_keys=True,allow_nan=False,separators=(',',':')).encode()

def freeze(tape, predictions, model, directory=ROOT, now=None):
    now=now or datetime.now(NPT)
    d=tape['end']
    built=datetime.fromisoformat(tape['built'])
    if not (predictions and tape['rev'] and stamp(d,15)<=built<=now and d==tape['cal'][-1]):
        raise ValueError('Unverified close or forecast')
    directory.mkdir(exist_ok=True,parents=True)
    dest=directory/(d+'.json')
    if dest.exists():return
    for s,r in predictions.items():
        if not (0<=r['prob']<=1 and isfinite(r['net']) and tape['firms'][s]['rows'][-1][0]==len(tape['cal'])-1):
            raise ValueError('Invalid forecast')
    record=dict(date=d,issued=now.isoformat(),source=tape['rev'],model=model,
        tape=sha256(encode(tape)).hexdigest(),predictions=predictions,
        closes={s:tape['firms'][s]['rows'][-1][4] for s in predictions})
    with tempfile.NamedTemporaryFile(dir=directory,delete=False) as f:
        f.write(encode(record))
    try:
        os.link(f.name,dest)
    except FileExistsError:
        pass
    finally:
        Path(f.name).unlink()

def net100(a,b):
    buy=cent(100*a*1.002)
    sell=cent(100*b*.998)
    cost=cent(buy+fee(buy))
    tax=cent(max(sell-buy,0)*.10)
    return cent(cent(sell-fee(sell)-tax)-cost)/cost

def evaluate(tape,model,directory=ROOT):
    cal=tape['cal']
    idx={d:i for i,d in enumerate(cal)}
    bars={s:{r[0]:r for r in f['rows']} for s,f in tape['firms'].items()}
    counts=dict(pending=0,late=0,other=0,scored=0,missing=0,origins=0,paired=0)
    means=[]
    for path in sorted(directory.glob('????-??-??.json')):
        r=json.loads(path.read_bytes())
        t=idx.get(r['date'])
        if r['model']!=model or t is None or path.stem!=r['date']:
            counts['other']+=1
            continue
        issued=datetime.fromisoformat(r['issued'])
        if issued<stamp(r['date'],15) or (t+1<len(cal) and issued>=stamp(cal[t+1],10,30)):
            counts['late']+=1
            continue
        if t+21>=len(cal):
            counts['pending']+=1
            continue
        counts['origins']+=1
        pred=r['predictions']
        n=ceil(len(pred)/10)
        top=sorted(pred,key=lambda s:(-pred[s]['net'],s))[:n]
        mom=sorted(pred,key=lambda s:(-pred[s]['momentum'],s))[:n]
        values={}
        for s,p in pred.items():
            b=bars.get(s,{})
            if t not in b or b[t][4]!=r['closes'][s] or outcome(b,t,len(cal)-1,20)[0]!='scored':
                counts['missing']+=1
                continue
            values[s]=net100(b[t+1][1],b[t+21][1])
            counts['scored']+=1
        groups=[[values[s] for s in group if s in values] for group in (top,mom,pred)]
        if all(groups):
            counts['paired']+=1
            means.append([mean(g) for g in groups]+[mean((pred[s]['prob']-int(v>0))**2 for s,v in values.items())])
    return dict(**counts,results=list(map(mean,zip(*means))) if means else None)

def bundle(tape,issue):
    from . import v6model
    model=json.loads((HERE/'v6model.json').read_bytes())
    context=json.loads((HERE/'v6context.json').read_bytes())
    sources = ['v6model.json','v6model.py','forward6.py','train.py','long.py','net.py']
    digest=sha256(b''.join((HERE/f).read_bytes().replace(b'\r\n',b'\n') for f in sources)).hexdigest()
    if tape['end']<model['trained_through']:raise ValueError('Forecast snapshot precedes training')
    predictions, drivers = v6model.latest(tape, model['weights'])
    if issue:freeze(tape,predictions,digest)
    return dict(model=digest,report=model['report'],trained=model['trained_through'],predictions=predictions,
                drivers=drivers,
                context=context if context['asof']==tape['end'] and context['source']['market_sha256']==sha256((HERE.parent/'desk/market.json').read_bytes()).hexdigest() else None,forward=evaluate(tape,digest))
