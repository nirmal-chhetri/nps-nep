"""Audit the saved final ledger without executing or modifying the selection rule."""
import csv
from decimal import Decimal as Dec, ROUND_HALF_UP
import json
import unittest

from forecast.research import final_test as run


def rows(file):
    with (run.OUT / (file+'.csv')).open(newline='') as stream:
        return list(csv.DictReader(stream))


def rounded(x):
    return x.quantize(Dec('.01'),rounding=ROUND_HALF_UP)


def audit():
    daily = rows('daily')
    calendar = [d['date'] for d in daily]
    picks = {d['date']:d['selected'].split() for d in rows('decisions')}
    pending, book = {}, {}
    cash, previous = Dec(run.START), Dec(0)
    totals = {key:Dec(0) for key in ('slip','broker','sebon','dp','tax')}
    gross = Dec(0)
    for i,row in enumerate(daily):
        day = row['date']
        cash += pending.pop(i,0) - (Dec(row['account'])-previous)
        previous = Dec(row['account'])
        for r in rows_by_date.get(day,[]):
            symbol = r['symbol']
            n = Dec(r['qty'])
            nominal = rounded(n*Dec(r['price']))
            selling = r['side']=='sell'
            assert nominal == Dec(r['nominal'])
            gross += nominal if selling else -nominal
            slip = rounded(nominal*Dec('.002'))
            amount = nominal-slip if selling else nominal+slip
            assert amount < 500000
            rate = ('.004' if amount<=50000 else '.0037') if day<'2024-05-14' else (
                '.0036' if amount<=50000 else '.0033')
            fee, levy = max(Dec(10),rounded(amount*Dec(rate))), rounded(amount*Dec('.00015'))
            tax = Dec(0)
            if selling:
                assert r['signal'] < day and symbol not in picks[r['signal']]
                basis,bought,qty = book.pop(symbol)
                for adj in adjustments:
                    if adj['symbol']==symbol and bought < adj['date']<=day and adj['bonus']:
                        qty += int(qty*Dec(adj['bonus']))
                assert qty==n
                gain = max(Dec(0),amount-fee-levy-basis+25)
                long = (run.D(day)-run.D(bought)).days>365
                rates = ('.075','.05') if day<'2026-07-17' else (
                    ('.10','.075') if day<'2026-09-22' else ('.05','.0375'))
                tax = rounded(gain*Dec(rates[long]))
                net = amount-fee-levy-25-tax
                assert rounded(net-basis)==Dec(r['pnl'])
                pending[i+2] = pending.get(i+2,0)+net
            else:
                assert symbol in picks[r['signal']] and calendar[i-4]==r['signal']
                assert symbol not in book and n%10==0
                net = amount+fee+levy+25
                assert cash>=net
                cash -= net
                book[symbol] = net,day,n
            assert net==Dec(r['net'])
            for key,val in zip(totals,(slip,fee,levy,Dec(25),tax)):
                assert val==Dec(r[key]),(r,key,val)
                totals[key] += val
        assert cash==Dec(row['cash']) and sum(pending.values())==Dec(row['pending'])
        assert cash+sum(pending.values())+Dec(row['marked'])==Dec(row['nav'])
        assert set(book)=={entry.split(':')[0] for entry in row['holdings'].split()}
    assert not book and not pending
    assert cash==run.START+gross-sum(totals.values())-previous
    return cash,gross


rows_by_date = run.defaultdict(list)
for trade in rows('main_trades'):
    rows_by_date[trade['date']].append(trade)
adjustments = rows('reference_changes')


class FinalTest(unittest.TestCase):
    def test_cash_and_fees(self):
        saved = json.loads((run.OUT/'results.json').read_bytes(),parse_float=Dec)
        cash,gross = audit()
        self.assertEqual(cash,saved['main']['final'])
        self.assertEqual(gross-(cash-run.START),saved['main']['total_cost'])
        self.assertEqual(saved['verdict'],'STOP')
        self.assertEqual(saved['protocol_sha256'],run.sha256((run.HERE/'final_protocol.md').read_text().encode()).hexdigest())

    def test_filing_cutoff(self):
        d = run.D('2024-11-01')
        old = (2024,1,d,{'eps':5})
        revision = (2024,1,d+7*run.DAY,{'eps':9})
        self.assertFalse(run.released([old],d+6*run.DAY))
        self.assertEqual(run.released([old,revision],d+7*run.DAY)[2024,1][1]['eps'],5)
        self.assertIsNone(run.released([old,old],d+7*run.DAY)[2024,1][1])
        for r in rows('ranking'):
            for key in ('filed','prior'):
                if r[key]:
                    self.assertLessEqual(run.D(r[key])+7*run.DAY,run.D(r['date']))

    def test_boundaries(self):
        self.assertEqual(run.tax_rate(run.D('2026-07-16'),365),.075)
        self.assertEqual(run.tax_rate(run.D('2026-07-17'),365),.10)
        self.assertEqual(run.tax_rate(run.D('2026-09-22'),366),.0375)
        self.assertEqual(run.tax_rate(run.D('2026-09-22'),365),.05)
        self.assertEqual(run.tax_rate(run.D('2026-09-22'),366,True),.10)
        self.assertEqual(run.bill(run.D('2024-05-13'),100,100)['broker'],40.08)
        self.assertEqual(run.bill(run.D('2024-05-14'),100,100)['broker'],36.07)
        self.assertEqual(run.bill(run.D('2024-05-14'),10,100)['broker'],10)

    def test_book_and_index(self):
        sessions,index,bars,sectors,filings,_,_ = run.read_sources()
        daily = rows('daily')
        first = sessions.index(run.D(daily[0]['date']))
        marks = {}
        for i,r in enumerate(daily,first):
            value = 0
            self.assertEqual(str(sessions[i]),r['date'])
            self.assertAlmostEqual(index[i]/index[first]*run.START,float(r['benchmark']),places=6)
            for pos in r['holdings'].split():
                name,n = pos.split(':')
                bar = bars[name][i]
                if run.valid(bar):
                    marks[name] = bar[3]
                value += marks[name]*int(n)
            self.assertAlmostEqual(value,float(r['marked']),places=2)
            for trade in rows_by_date.get(r['date'],[]):
                bar = bars[trade['symbol']][i]
                self.assertEqual(bar[0],float(trade['price']))
                self.assertGreater(bar[1],bar[2])
                self.assertGreaterEqual(bar[4],100*float(trade['qty']))
        # Removing future prices and filings cannot alter earlier ranks.
        i = sessions.index(run.D('2024-06-10'))
        earlier = {s:[r for r in records if r[2] <= sessions[i]] for s,records in filings.items()}
        cut = run.screen(i,sessions[:i+1],{s:v[:i+1] for s,v in bars.items()},sectors,earlier)
        self.assertEqual([r['symbol'] for r in cut],[r['symbol'] for r in rows('ranking') if r['date']==str(sessions[i])])
