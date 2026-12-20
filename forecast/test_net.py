"""Offline independent checks for the after-cost experiments.

Run python -B forecast/test_net.py -v from the kit root. Node is optional for the
direct sandbox comparison. No source files are changed.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import shutil
from statistics import mean
import subprocess
import sys
import unittest

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import net


def js_flows(pairs):
    code = """
const paper=require(process.argv[1]),cash={tax:.10,slip:.002};
const pairs=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const flows=pairs.map(([p,q])=>{
 const b=paper.estimate(cash,'buy',10,p);
 const s=paper.estimate(cash,'sell',10,q,b.gross/10);
 return [b.net,s.net,s.tax];
});
process.stdout.write(JSON.stringify(flows));
"""
    return json.loads(subprocess.check_output(
        ['node','-e',code,str(HERE.parent/'desk'/'paper.js')],
        input=json.dumps(pairs).encode()))


def audit_path(bars, t, h, last):
    """Independent scalar version, with the two raw opening prices returned."""
    if t+1+h>last:
        return 'pending',None
    prev=bars[t]
    for k in range(t+1,t+h+2):
        bar=bars.get(k)
        if not bar:
            return 'absent',None
        _,op,hi,lo,close,volume,turn,change=bar
        if min(op,hi,lo,close,volume,turn)<=0 or lo>min(op,close) or hi<max(op,close):
            return 'invalid',None
        if abs((close-prev[4])*100/prev[4]-change)>.020000001:
            return 'discontinuity',None
        if k==t+1 or k==t+h+1:
            side='entry' if k==t+1 else 'exit'
            if hi==lo:
                return side+'_single_price',None
            if volume<1000:
                return side+'_thin',None
        prev=bar
    return 'scored',(bars[t+1][1],bars[t+h+1][1])


class CostStudyChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=(HERE.parent/'desk'/'market.json').read_bytes()
        cls.snapshot=json.loads(cls.raw)
        cls.data=json.loads((HERE/'net.json').read_bytes())
        cls.origin=cls.data['predictions']
        cls.dates,cls.x,cls.bars=net.build_inputs(cls.snapshot)

    def test_inputs_and_same_cohorts(self):
        self.assertEqual(sha256(self.raw).hexdigest(),self.data['input_sha256'])
        self.assertEqual(self.data['asof'],self.snapshot['end'])
        self.assertEqual(list(self.origin),self.snapshot['cal'][-101:])
        one=json.loads((HERE/'out.json').read_bytes())
        self.assertEqual(one['report']['input_sha256'],self.data['input_sha256'])
        for d,values in self.origin.items():
            self.assertEqual(set(values),set(one['experimental'][d]))
            for values_by_h in values.values():
                self.assertEqual(set(values_by_h),{'3','5','10'})
                for p,r in values_by_h.values():
                    self.assertTrue(0<=p<=1 and math.isfinite(r))

    def test_maturity_boundaries_and_controls(self):
        for key,report in self.data['report'].items():
            h=int(key)
            self.assertEqual(report['issued'],report['scored']+report['pending']+report['excluded'])
            self.assertEqual(report['dates'],100-h)
            self.assertEqual(sum(v['n'] for v in report['calibration']),report['scored'])
            self.assertEqual(report['last_exit'],self.dates[-1])
            self.assertEqual(report['end'],self.dates[-2-h])
            labels=net.outcomes(self.x,self.bars,h)
            for f in report['folds']:
                self.assertLessEqual(f['trained_through'],f['origin'])
                cutoff=self.dates.index(f['origin'])
                self.assertLessEqual(self.dates.index(f['last_training_origin'])+1+h,cutoff)
                resolved=labels[labels.y.notna()&(labels.day+1+h<=cutoff)]
                self.assertEqual(len(resolved),f['training'])
                self.assertAlmostEqual(resolved.groupby('day').y.mean().mean(),f['base_return'])
                positive=resolved.y.gt(0).groupby(resolved.day).mean().mean()
                self.assertAlmostEqual(positive,f['base_probability'])
            for loss in ['brier','mae','mse']:
                pair=report['comparison'][loss]
                self.assertAlmostEqual(pair['delta'],report['base'][loss]-report['model'][loss])
                self.assertEqual(pair['interval'],pair['blocks']['20'])
                self.assertLessEqual(*pair['interval'])

    def test_open_to_open_gaps_and_liquidity(self):
        n=8
        cube=np.tile(np.array([100.,106.,94.,100.,1000.,100000.,0.]),(n,1,1))
        seen=np.ones((n,1),dtype=bool)
        valid=seen.copy()
        linked=seen.copy()
        d=pd.DataFrame(dict(day=[0,4],j=[0,0]))
        def outcome():
            return net.outcomes(d,(cube,seen,valid,linked),3)
        cube[1,0,0]=99.
        cube[4,0,0]=104.
        cube[3,0,0]=94.
        self.assertAlmostEqual(outcome().y.iloc[0],net.returns(99.,104.))
        self.assertEqual(outcome().status.iloc[1],'pending')
        cube[1,0,4]=999.
        self.assertEqual(outcome().status.iloc[0],'entry_thin')
        cube[1,0,4]=1_000.
        cube[4,0,4]=100.
        self.assertEqual(outcome().status.iloc[0],'exit_thin')
        cube[4,0,4]=1_000.
        cube[4,0,:4]=100.
        self.assertEqual(outcome().status.iloc[0],'exit_single_price')
        cube[1,0,:4]=100.
        self.assertEqual(outcome().status.iloc[0],'entry_single_price')
        cube[1,0,1]=106.
        seen[2,0]=False
        self.assertEqual(outcome().status.iloc[0],'absent')
        seen[2,0]=True
        valid[2,0]=False
        self.assertEqual(outcome().status.iloc[0],'invalid')
        valid[2,0]=True
        linked[2,0]=False
        self.assertEqual(outcome().status.iloc[0],'discontinuity')

    def test_rounding_and_minimum_fee(self):
        self.assertEqual(float(net.fees(1000.)),35.15)
        self.assertEqual(float(net.money(-1.005)),-1.01)
        self.assertEqual(float(net.money(1.005)),1.01)
        self.assertLess(float(net.returns(100.,100.)),0.)
        self.assertEqual(float(net.cashflows(200.,100.)[2]),0.)
        self.assertGreater(float(net.cashflows(100.,200.)[2]),0.)

    @unittest.skipUnless(shutil.which('node'),'Node required to call sandbox code')
    def test_reconstruct_all_fills_and_rescore(self):
        # Compare every complete held-out position plus prices near all fee boundaries.
        bars={s:{r[0]:r for r in f['rows']} for s,f in self.snapshot['firms'].items()}
        cal=self.snapshot['cal']
        pairs=[((v+off)/10/1.002,(v-off)/10/.998)
               for v in (50_000,500_000,2_000_000,10_000_000) for off in (-.01,0,.01)]
        cases=[]
        counts=defaultdict(Counter)
        for day,stocks in self.origin.items():
            i=cal.index(day)
            for s,estimates in stocks.items():
                for h,(p,r) in estimates.items():
                    status,prices=audit_path(bars[s],i,int(h),len(cal)-1)
                    counts[h][status]+=1
                    if prices is not None:
                        cases.append((h,day,p,r))
                        pairs.append(prices)
        flows=js_flows(pairs)
        self.assertEqual(len(flows),len(pairs))
        python=np.asarray(net.cashflows(*np.asarray(pairs).T)).T
        np.testing.assert_array_equal(flows,python)
        scores=defaultdict(lambda:defaultdict(list))
        for (h,d,p,r),(b,s,tax) in zip(cases,flows[12:]):
            change=(round(s*100)-round(b*100))/round(b*100)
            scores[h][d].append((change>0,change,(p-(change>0))**2,abs(r-change),(r-change)**2))
        for h,dates in scores.items():
            report=self.data['report'][h]
            self.assertEqual(dict(counts[h]),report['status'])
            values=np.asarray([np.mean(rows,axis=0) for rows in dates.values()]).mean(axis=0)
            expected=[report['positive_rate'],report['mean_return'],
                      *[report['model'][k] for k in ('brier','mae','mse')]]
            np.testing.assert_allclose(values,expected,rtol=0,atol=1e-8)

    def test_refit_without_post_origin_data(self):
        # Refit the longest horizon after removing every later quote and index value.
        snapshot=json.loads(self.raw)
        date=self.data['report']['10']['folds'][0]['origin']
        offset=snapshot['cal'].index(date)
        for firm in snapshot['firms'].values():
            firm['rows']=[r for r in firm['rows'] if r[0]<=offset]
            firm.pop('quote',None)
            firm.pop('report',None)
        for i in range(offset+1,len(snapshot['cal'])):
            snapshot['index'][i]=1.
        dates,x,bars=net.build_inputs(snapshot)
        t=dates.index(date)
        labels=net.outcomes(x,bars,10)
        self.assertFalse(labels.loc[labels.day+11>t,'y'].notna().any())
        with threadpool_limits(limits=1):
            one,log=net.fit_block(x,labels,dates,t,t+1)
        self.assertEqual(log['scored'],0)
        actual=one[['prob','estimate']].to_numpy()
        expected=np.array([self.origin[date][s]['10'] for s in one.symbol])
        np.testing.assert_allclose(actual,expected,atol=1e-8,rtol=0)


if __name__=='__main__':
    unittest.main()
