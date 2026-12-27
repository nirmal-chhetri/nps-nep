"""One pre-specified portfolio reconstruction. Run from repo root, no app changes."""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import zipfile

import numpy as np
import pandas as pd
from forecast import fund

HERE = Path(__file__).resolve().parent
CACHE = HERE.parents[1] / '.venv'
OUT = HERE / 'final'
START = 1_000_000
D = date.fromisoformat
DAY = timedelta(days=1)


def read_sources():
    """Fetch only missing raw files and verify every input against the frozen manifest."""
    manifest = json.loads((fund.HERE / 'fund.json').read_bytes())['source']
    snapshot = fund.MARKET.read_bytes()
    assert sha256(snapshot).hexdigest() == manifest['market_sha256']
    market = json.loads(snapshot)
    folder = CACHE / 'final-inputs'
    folder.mkdir(exist_ok=True, parents=True)

    def verified(path, url, digest):
        raw = path.read_bytes() if path.exists() else fund.fetch(url)
        if sha256(raw).hexdigest() != digest:
            raise ValueError(f'Wrong vintage {path}')
        if not path.exists():
            path.write_bytes(raw)
        return raw

    data, _, div = [json.loads(verified(folder / Path(name).name, manifest['base'] + name,
                                       manifest['sha256'][name])) for name in fund.FILES]
    url = 'https://codeload.github.com/binayabaral/nepal-market-data/zip/' + market['rev']
    raw = verified(CACHE / 'desk-dec17.zip', url, market['hashes'][0])
    sessions = [D(d) for d in market['cal'] if d >= '2020-01-01']
    assert sessions[-1] == D('2026-12-17') and sessions == sorted(set(sessions))
    bars, sectors = {}, {}
    with zipfile.ZipFile(io.BytesIO(raw)) as files:
        root = 'nepal-market-data-' + market['rev'] + '/data/'
        symbols = pd.read_csv(files.open(root + 'reference/nepse-symbols.csv'), keep_default_na=False)
        ordinary = set(symbols.loc[symbols.instrument_type == 'ordinary', 'symbol'])
        for s in sorted({row['symbol'] for row in data} | {'NEPSE_INDEX'}):
            if s != 'NEPSE_INDEX' and s not in ordinary:
                continue
            df = pd.read_csv(files.open(root + 'nepse/' + s + '.csv'), index_col='published_date')
            frame = df[~df.index.duplicated(keep=False)].reindex([d.isoformat() for d in sessions])
            if s == 'NEPSE_INDEX':
                np.testing.assert_allclose(frame.close, market['index'][-len(sessions):], atol=.005)
                index = frame.close.to_numpy()
                continue
            sectors[s] = market['firms'].get(s, {}).get('sector') or 'Unknown'
            bars[s] = frame[['open','high','low','close','traded_quantity','per_change']].to_numpy(float)
    filings, bonuses = defaultdict(list), defaultdict(list)
    for s, period, filed, row in fund.releases(data, sessions[-1]):
        if s not in bars:
            continue
        year, q = int(period[:4]) - 57, int(period[-1])
        # Reject implausible quarter labels even if the document carries an earlier date.
        if row.get('fy') != f'{year}-{year+1}' or filed < date(year + int(q != 1), (10,1,4,7)[q-1], 1):
            continue
        filings[s].append((year, q, filed, row))
    for j, bonus, _, _, announced, closure, _ in div['records']:
        if bonus and fund.day(closure) and fund.day(announced) and announced <= closure and float(bonus) > 0:
            bonuses[div['symbols'][j]].append((D(closure), float(bonus)/100))
    return sessions, index, bars, sectors, filings, bonuses, dict(
        archive=market['hashes'][0], filings=manifest['sha256'], priced=len(bars),
        missing=sorted({r['symbol'] for r in data} - bars.keys()),
        dormant=sorted(bars.keys() - market['firms'].keys()))


def valid(bar):
    o, h, l, c, v, _ = bar
    return np.isfinite(bar[:5]).all() and 0 < l <= min(o,c) <= max(o,c) <= h and v > 0


def reset_ratio(prev, bar):
    """Implied old price / new reference. A change alone cannot establish a bonus."""
    c, pct = bar[3], bar[5]
    if not np.isfinite(pct) or pct <= -100 or not prev or c <= 0:
        return None
    if abs(100*(c/prev-1)-pct) <= .020000001:
        return 1.
    return prev*(1+pct/100)/c


def profitability(row):
    eps, book, profit = (row.get(k) for k in ('eps','net_worth_per_share','profit'))
    if (not fund.valid(eps) or not fund.valid(book) or book <= 0 or abs(eps) > book or
            (fund.valid(profit) and eps*profit < 0)):
        return None
    return eps/book


def released(records, when):
    known = {}
    for y, q, filed, row in records:
        if filed + 7*DAY > when:
            continue
        k = (y,q)
        if k not in known or known[k][0] < filed:
            known[k] = (filed,row)
        elif known[k][0] == filed:
            known[k] = (filed,None)
    return known


def screen(i, sessions, bars, sectors, filings):
    candidates = []
    for s in bars:
        known = released(filings.get(s, ()), sessions[i])
        if not known:
            continue
        y, q = max(known)
        filed, row = known[y,q]
        quality = profitability(row or {})
        if not quality or quality <= 0 or sessions[i] - filed > 120*DAY:
            continue
        history = bars[s][min(i-20,bisect_left(sessions,filed)-1):i+1]
        if len(history)<21 or not all(map(valid,history)):
            continue
        if any(reset_ratio(a[3],b) != 1 for a,b in zip(history, history[1:])):
            continue
        volume = float(np.median(history[-20:,4]))
        if volume < 1000:
            continue
        prior_date, prior = known.get((y-1,q),(None,None))
        last = profitability(prior or {})
        candidates.append(dict(symbol=s, sector=sectors[s], period=f'{y}Q{q}', filed=filed,
            prior=prior_date, close=history[-1,3], volume=volume, quality=quality,
            value=row['net_worth_per_share']/history[-1,3], growth=quality-last if last is not None else None))
    if not candidates:
        return []
    frame = pd.DataFrame(candidates)
    groups = frame.groupby('period')
    for col in ('quality','growth','value'):
        n = groups[col].transform('count')
        frame[col+'_rank'] = ((groups[col].rank()-1)/(n-1)).where(n>=5,.5).fillna(.5)
    frame['score'] = frame[['quality_rank','growth_rank','value_rank']].mean(axis=1)
    frame['peers'] = groups.symbol.transform('size')
    return frame[frame.peers>=10].sort_values(['score','symbol'],ascending=[False,True]).to_dict('records')


def signals(sessions, index, bars, sectors, filings):
    start = bisect_right(sessions,date(2021,12,17))-1
    dates = [start]+[bisect_left(sessions,date(y,m,10)) for y in range(2022,2027) for m in (3,6,9,12)]
    picks, decisions, ranked = {}, [], []
    for i in dates:
        moving = index[i-199:i+1].mean()
        slots = 0 if i == dates[-1] else 5 if index[i] < moving else 10
        rows = screen(i,sessions,bars,sectors,filings) if slots else []
        used = Counter()
        picks[i] = {}
        for row in rows:
            s, group = row['symbol'], row['sector']
            selected = len(picks[i]) < slots and used[group] < 2
            if selected:
                used[group] += 1
                picks[i][s] = row
            ranked.append(dict(date=sessions[i], selected=selected, **row))
        decisions.append(dict(date=sessions[i], nepse=index[i], sma200=moving, slots=slots,
                              eligible=len(rows), pairs=sum(pd.notna(r['growth']) for r in rows),
                              selected=' '.join(picks[i])))
    return picks, decisions, ranked


def money(x):
    return math.floor(float(x)*100+.500000001)/100


def tax_rate(when, age, stress=False):
    if stress:
        return .10
    if when < date(2026,7,17):
        return .05 if age>365 else .075
    if when < date(2026,9,22):
        return .075 if age>365 else .10
    return .0375 if age>365 else .05


@dataclass
class Position:
    qty: float
    price: float
    basis: float
    bought: date
    cost: float
    unlock: int = 0


def bill(when, qty, price, stress=False, holding=None):
    sell = holding is not None
    nominal = money(qty*price)
    slip = money(nominal*(.005 if stress else .002))
    gross = money(nominal+(-slip if sell else slip))
    old = when < date(2024,5,14)
    rates = (.004,.0037,.0034,.003,.0027) if old else (.0036,.0033,.00306,.0027,.0024)
    commission = max(10,money(gross*rates[bisect_left([50000,500000,2000000,10000000],gross)]))
    levy, dp = money(.00015*gross), 25
    tax = 0
    if sell:
        gain = max(0,gross-commission-levy-holding.basis)
        tax = money(gain*tax_rate(when,(when-holding.bought).days,stress))
    net = money(gross+(-1 if sell else 1)*(commission+levy+dp+tax))
    return dict(nominal=nominal, slip=slip, broker=commission, sebon=levy, dp=dp, tax=tax, net=net)


def size(when, price, budget, cap, stress):
    qty = 10*math.floor(min(budget/price, cap)/10)
    while qty>0 and bill(when,qty,price,stress)['net']>budget:
        qty -= 10
    return max(0,qty)


def liquid(bar, qty):
    return valid(bar) and bar[1]>bar[2] and bar[4]>=max(1000,qty*100)


def update(s, d, i, pos, bar, bonuses, mode, events):
    ratio = reset_ratio(pos.price,bar)
    if ratio != 1:
        before = pos.qty
        matches = [b for day,b in bonuses[s] if pos.bought<day and abs((day-d).days)<=7
                   and ratio and abs(1+b-ratio)<=.005]
        if mode == 'continuity' and ratio:
            pos.qty *= ratio
        if mode == 'matched' and len(matches)==1:
            pos.qty += math.floor(pos.qty*matches[0]+1e-8)
            pos.unlock = i+60
        events.append(dict(date=d,symbol=s,implied=ratio,before=before,after=pos.qty,
                           bonus=matches[0] if len(matches)==1 else None))
    pos.price = bar[3]



def simulate(sessions,index,bars,picks,bonuses,mode='matched',stress=False):
    start = min(picks)
    cash, account = START, 0
    renewals = {bisect_right(sessions,date(y,12,17))-1 for y in range(2021,2026)}
    pending, holdings, selling, buys = defaultdict(float), {}, {}, {}
    diary, fills, events, missed = [], [], [], []
    for i in range(start,len(sessions)):
        d = sessions[i]
        cash = money(cash + pending.pop(i,0))
        if i in renewals:
            cash -= 150
            account += 150
        for s,p in list(holdings.items()):
            bar = bars[s][i]
            if valid(bar):
                update(s,d,i,p,bar,bonuses,mode,events)
            if s not in selling:
                continue
            if i < p.unlock or not liquid(bar,p.qty):
                missed.append(dict(date=d,symbol=s,side='sell',reason='bonus lock' if i<p.unlock else 'fill'))
                continue
            charge = bill(d,p.qty,bar[0],stress,p)
            pending[i+2] += charge['net']
            fills.append(dict(date=d,signal=selling.pop(s),symbol=s,side='sell',qty=p.qty,
                              price=bar[0],pnl=round(charge['net']-p.cost,2),**charge))
            del holdings[s]
        for s,qty,slot,decision in buys.pop(i,[]):
            bar = bars[s][i]
            if valid(bar):
                qty = size(d,bar[0],min(slot,cash),qty,stress)
            if not qty or not liquid(bar,qty) or len(holdings)>=10 or s in holdings:
                missed.append(dict(date=d,symbol=s,side='buy',reason='size, holdings or fill'))
                continue
            charge = bill(d,qty,bar[0],stress)
            cash = money(cash-charge['net'])
            holdings[s] = Position(qty,bar[3],money(charge['net']-charge['dp']),d,charge['net'])
            fills.append(dict(date=d,signal=decision,symbol=s,side='buy',qty=qty,price=bar[0],pnl=None,**charge))
        marked = money(sum(p.qty*p.price for p in holdings.values()))
        receivable = money(sum(pending.values()))
        writeoff = marked if i == len(sessions)-1 else 0
        wealth = money(cash+receivable+marked-writeoff)
        assert cash>=0 and wealth>0 and len(holdings)<=10
        diary.append(dict(date=d,nav=wealth,cash=cash,pending=receivable,marked=marked,
                          writeoff=writeoff,account=account,nepse=index[i],
                          benchmark=START*index[i]/index[start],
                          holdings=' '.join(f'{s}:{p.qty:g}' for s,p in sorted(holdings.items()))))
        if i in picks:
            selected = picks[i]
            for s in holdings.keys()-selected.keys():
                selling.setdefault(s,d)
            orders = buys[i+4] = []
            for s,r in selected.items():
                if s in holdings:
                    continue
                slot = wealth/10
                qty = size(d,r['close'],slot,r['volume']*.01,stress)
                if qty:
                    orders.append((s,qty,slot,d))
                else:
                    missed.append(dict(date=d,symbol=s,side='buy',reason='signal size'))
    assert abs(sum(f['pnl'] or 0 for f in fills)-account-sum(p.cost for p in holdings.values())
               -(wealth-START)) < .01
    return pd.DataFrame(diary), pd.DataFrame(fills), events, missed


def drawdown(a):
    return float((a/np.maximum.accumulate(a)-1).min())


def bootstrap(a,b):
    x = np.diff(np.log(a))-np.diff(np.log(b))
    n = len(x)
    rng = np.random.default_rng(1701)
    starts = rng.integers(n,size=(5000,math.ceil(n/60)))
    # Accumulate block sums instead of allocating a daily path per sample.
    cumulative = np.r_[0,np.cumsum(np.r_[x,x])]
    lengths = np.minimum(60,n-60*np.arange(starts.shape[1]))
    sums = (cumulative[starts+lengths]-cumulative[starts]).sum(axis=1)
    return np.quantile(sums/n,[.025,.975]).tolist()


def summarize(nav,trades,events,misses):
    dates = nav.date.tolist()
    years = (dates[-1]-dates[0]).days/365.25
    a,b = nav.nav.to_numpy(),nav.benchmark.to_numpy()
    # Include opening account charge in first interval.
    a = a.copy()
    a[0] = START
    boundaries = [bisect_right(dates,date(y,12,17))-1 for y in range(2021,2027)]
    def period(i,j):
        r,t = a[j]/a[i]-1,b[j]/b[i]-1
        return dict(start=str(dates[i]),end=str(dates[j]),portfolio=r,index=t,lead=r-t)
    annual = [period(i,j) for i,j in zip(boundaries,boundaries[1:])]
    first = dates.index(trades.date.iloc[0])-1
    full = period(0,-1)
    recent = period(boundaries[-3],-1)
    live = period(first,-1)
    growth,base = (a[-1]/a[0])**(1/years)-1,(b[-1]/b[0])**(1/years)-1
    fees = {k:round(float(trades[k].sum()),2) for k in ('slip','broker','sebon','dp','tax')}
    fees['account'] = int(nav.account.iloc[-1])
    return dict(full=full,annual=annual,recent=recent,from_deployment=live,final=float(a[-1]),
                benchmark=float(b[-1]),cagr=growth,index_cagr=base,drawdown=drawdown(a),
                index_drawdown=drawdown(b),interval_daily_log=bootstrap(a,b),
                buys=int((trades.side=='buy').sum()),sales=int((trades.side=='sell').sum()),
                profitable=int((trades.pnl>0).sum()),exposure=float((nav.marked/nav.nav).mean()),
                writeoff=float(nav.writeoff.iloc[-1]),unresolved=nav.holdings.iloc[-1],
                costs=fees,total_cost=round(sum(fees.values()),2),breaks=len(events),
                misses=dict(Counter(m['side']+' '+m['reason'] for m in misses)))


def decision(main, stress):
    return dict(positive=main['cagr']>0, margin=main['cagr']-main['index_cagr']>=.02,
                consistency=sum(y['lead']>0 for y in main['annual'])>=3,
                recent=main['recent']['lead']>0, risk=main['drawdown']>=main['index_drawdown'],
                deployment=main['from_deployment']['lead']>0, stress=stress['full']['lead']>0,
                uncertainty=main['interval_daily_log'][0]>0)


def proxy(dates, index):
    """Frictional notional index on the same closing dates, not a tradable fund."""
    budget = START-5*150
    units = (budget-25)/(index[0]*(1+.002)*(1+.0034+.00015))
    buy = bill(dates[0],units,index[0])
    pos = Position(units,index[0],buy['net']-25,dates[0],buy['net'])
    sell = bill(dates[-1],units,index[-1],holding=pos)
    return dict(final=round(sell['net']+budget-buy['net'],2),buy=buy,sell=sell)


def distribution_audit(nav):
    """Outside the frozen test. Illustrate coverage without changing cash or trades."""
    div = json.loads((CACHE/'final-inputs/history.json').read_bytes())
    days = list(nav.date)
    ledger = []
    for j,bonus,cash,_,ann,close,fy in div['records']:
        s = div['symbols'][j]
        if not ann or not fund.day(close) or ann>=close or not days[0]<D(close)<=days[-1]:
            continue
        prior = nav.holdings.iloc[bisect_left(days,D(close))-1]
        shares = int(dict(p.split(':') for p in prior.split()).get(s,0))
        if shares:
            ledger.append(dict(symbol=s,period=fy,closure=close,shares=shares,
                               cash_per_100=float(cash or 0),bonus_pct=float(bonus or 0),
                               gross_if_par_100=shares*float(cash or 0)))
    return ledger


def main():
    sessions,index,bars,sectors,filings,bonuses,meta = read_sources()
    picks,dates,ranks = signals(sessions,index,bars,sectors,filings)
    OUT.mkdir(exist_ok=True)
    def save(name, rows):
        pd.DataFrame(rows).to_csv(OUT/(name+'.csv'),index=False,float_format='%.8f',lineterminator='\n')
    save('decisions',dates)
    save('ranking',ranks)
    results = dict(inputs=meta,protocol_sha256=sha256((HERE/'final_protocol.md').read_text().encode()).hexdigest(),
                   index_proxy=proxy(sessions[min(picks):],index[min(picks):]))
    for label in ('main','stress','raw','continuity'):
        mode = 'matched' if label in ('main','stress') else label
        nav,trades,events,misses = simulate(sessions,index,bars,picks,bonuses,mode,label=='stress')
        results[label] = summarize(nav,trades,events,misses)
        save(label+'_trades',trades)
        if label=='main':
            save('daily',nav)
            save('distribution_audit',distribution_audit(nav))
            save('reference_changes',events)
            save('missed',misses)
        print(label,results[label]['full'],results[label]['buys'])
    checks = decision(results['main'],results['stress'])
    results.update(checks=checks,verdict='REVIEW' if all(checks.values()) else 'STOP')
    (OUT/'results.json').write_text(json.dumps(results,indent=2,allow_nan=False,default=lambda x:x.item())+'\n',encoding='utf8')
    print(results['verdict'],checks)


if __name__ == '__main__':
    main()
