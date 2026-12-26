"""Offline leakage tests and direct re-scoring of the shipped forecast archive."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import mean
import sys
import unittest

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import train


def independently_label(market):
    """Scalar reconstruction from the source rows, excluding post-gap outcomes."""
    calendar = market['cal']
    first=max(0,len(calendar)-360)
    result=defaultdict(dict)
    for name,company in market['firms'].items():
        observed={row[0]:row for row in company['rows'] if row[0]>=first}
        bars={t:r for t,r in observed.items()
              if all(math.isfinite(v) for v in r) and min(r[1:7])>0
              and r[3]<=r[1]<=r[2] and r[3]<=r[4]<=r[2]}
        def linked(t):
            return (t in bars and t-1 in bars and
                    abs((bars[t][4]-bars[t-1][4])*100/bars[t-1][4]-bars[t][7])<=.020000001)
        count=0
        for t in sorted(bars):
            count=count+1 if linked(t) else 0
            if count<20:
                continue
            if t+1==len(calendar):
                y='pending'
            elif t+1 not in observed:
                y='absent'
            elif t+1 not in bars:
                y='invalid'
            elif not linked(t+1):
                y='discontinuity'
            else:
                change=bars[t+1][4]-bars[t][4]
                y=2 if change>0 else (0 if change<0 else 1)
            result[calendar[t]][name]=y
    return result


def scores(probs,labels):
    """Use Python sums, including one mean per date, independently of train.py."""
    days=defaultdict(list)
    for date,records in probs.items():
        daily=defaultdict(list)
        for name,p in records.items():
            y=labels[date][name]
            if type(y)!=int:
                continue
            daily['brier'].append(1-2*p[y]+sum(v*v for v in p))
            daily['accuracy'].append(float(p.index(max(p))==y))
            daily['logloss'].append(-math.log(p[y]))
            if y!=1:
                daily['move'].append((p[2]/(p[2]+p[0])-int(y==2))**2)
        for k,v in daily.items():
            days[k].append(mean(v))
    return {k:mean(v) for k,v in days.items()}


class ForecastChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=(HERE.parent/'desk'/'market.json').read_bytes()
        cls.market=json.loads(cls.raw)
        cls.output=json.loads((HERE/'out.json').read_bytes())
        cls.report=cls.output['report']
        cls.labels=independently_label(cls.market)

    def test_provenance(self):
        self.assertEqual(sha256(self.raw).hexdigest(),self.report['input_sha256'])
        for k in ['protocol','extension']:
            raw=(HERE/(k+'.md')).read_bytes()
            self.assertEqual(sha256(raw.replace(b'\r\n',b'\n')).hexdigest(),self.report[k+'_sha256'])
        self.assertEqual(self.output['asof'],self.market['end'])

    def test_probability_ranges_and_complete_origin_cohorts(self):
        calendar=self.market['cal']
        self.assertEqual(self.report['order'],['down','flat','up'])
        for field in ['predictions','experimental']:
            fo=self.output[field]
            self.assertEqual(list(fo),calendar[-101:])
            for day,values in fo.items():
                self.assertEqual(set(values),set(self.labels[day]))
                for p in values.values():
                    self.assertEqual(len(p),3)
                    self.assertTrue(all(math.isfinite(v) and 0<=v<=1 for v in p))
                    self.assertAlmostEqual(sum(p),1,places=12)

    def test_outcomes_and_exclusions(self):
        history=self.market['cal'][-101:-1]
        c=Counter(y for d in history for y in self.labels[d].values())
        self.assertEqual([c[i] for i in range(3)],self.report['classes'])
        self.assertEqual(sum(c.values()),self.report['issued'])
        self.assertEqual(c[0]+c[2],self.report['moves'])
        self.assertEqual(c[1]+self.report['moves'],self.report['scored'])
        for why in ('absent','invalid','discontinuity'):
            self.assertEqual(c[why],self.report['status'].get(why,0))
        recent=self.labels[self.output['asof']]
        self.assertEqual(set(recent.values()),{'pending'})
        self.assertEqual(len(recent),self.report['latest'])

    def test_fold_boundaries(self):
        report=self.report
        self.assertEqual(report['start'],self.market['cal'][-100])
        self.assertEqual(report['end'],self.market['cal'][-1])
        self.assertEqual(report['dates'],100)
        self.assertEqual(report['blend_fit']['last_target'],report['folds'][0]['origin'])
        all_folds=[report['blend_fit'],*report['folds'],report['latest_fit']]
        for f in all_folds:
            self.assertLessEqual(f['trained_through'],f['origin'])
        for a,b in zip(all_folds,all_folds[1:]):
            self.assertLess(a['last_origin'],b['origin'])
            self.assertEqual(a['training']+a['scored'],b['training'])

    def test_independent_frequency_baseline(self):
        forecast={}
        for f in self.report['folds']+[self.report['latest_fit']]:
            totals=[1.,1.,1.]
            for d,rows in self.labels.items():
                if d>=f['origin']:
                    continue
                c=Counter(v for v in rows.values() if type(v)==int)
                n=sum(c.values())
                if n:
                    for k in range(3): totals[k]+=c[k]/n
            estimate=[v/sum(totals) for v in totals]
            for d in self.output['predictions']:
                if f['origin']<=d<=f['last_origin']:
                    forecast[d]={name:estimate for name in self.labels[d]}
                    if self.report['weight']==0:
                        for actual in self.output['predictions'][d].values():
                            self.assertLess(max(abs(a-b) for a,b in zip(estimate,actual)),1e-6)
        metric=scores(forecast,self.labels)
        for k,v in metric.items():
            self.assertAlmostEqual(v,self.report['models']['frequency'][k],places=11)

    def test_independent_rounded_scoring(self):
        for field,model in [('predictions','ensemble'),('experimental','experimental')]:
            for k,v in scores(self.output[field],self.labels).items():
                expected=self.report['models'][model][k]
                self.assertLess(abs(v-expected),.0001 if k=='accuracy' else .000003)

    def test_calibration_and_regimes(self):
        for name in ('calibration','experimentalCalibration'):
            for j,label in enumerate(['down','flat','up']):
                c=self.report[name][label]
                self.assertEqual(sum(r['n'] for r in c['bins']),self.report['scored'])
                self.assertAlmostEqual(c['actual']*self.report['scored'],self.report['classes'][j])
        for key in ('dates','scored'):
            self.assertEqual(sum(v[key] for v in self.report['regimes'].values()),self.report[key])

    def test_exact_rounding(self):
        source=np.array([[1/3]*3,[.0019999,.9880001,.01],[0.,1.,0.]])
        p=train.rounded(source)
        np.testing.assert_allclose(p.sum(axis=1),1)
        self.assertTrue((np.abs(source-p)<1e-6).all())

    def test_chart_signals_match_the_chart_fixture(self):
        closes=[100,102,103,100,96,96,95,98,101,103,106,106,102,106,107,112,
                109,114,108,109,106,99,95,93,96,97,106,98,91,100,108]
        cube=np.array([[[c,c+1+i%4,c-1-i%3,c,i+1,c*(i+1),0.]]
                       for i,c in enumerate(closes)])
        frame=train.chart_signals(pd.DataFrame({'day':[30],'j':[0]}),cube)
        row=frame.iloc[0]
        self.assertAlmostEqual(row.cmf,-.09234772978959026)
        self.assertAlmostEqual(row.signed_volume,26/430)
        self.assertAlmostEqual(np.exp(row.volume_trend),29/19)
        self.assertAlmostEqual(row.range_ratio,208/145)
        self.assertAlmostEqual(row.stochastic,19/27)
        self.assertAlmostEqual(row.vwap_gap,108/102.38217054263566-1)

    def test_hide_all_later_observations_and_refit_first_date(self):
        # Remove all rows after the first holdout origin and blank all future
        # index values. Quote/report metadata is also removed. The slice is
        # anchored to the same calendar so historical fitting length is unchanged.
        origin=self.report['folds'][0]['origin']
        snapshot=json.loads(self.raw)
        cutoff=snapshot['cal'].index(origin)
        for f in snapshot['firms'].values():
            f['rows']=[r for r in f['rows'] if r[0]<=cutoff]
            f.pop('quote',None)
            f.pop('report',None)
        for k in range(cutoff+1,len(snapshot['index'])):
            snapshot['index'][k]=1.
        dates,x=train.panel(snapshot)
        d=dates.index(origin)
        self.assertTrue(x.loc[x.day==d,'y'].eq(-1).all())
        self.assertFalse(x.day.gt(d).any())
        with threadpool_limits(limits=1):
            frame,models,_=train.fit_block(x,dates,d,d+1)
        for field,prob in [('predictions',train.blend(models,self.report['weight'])),
                           ('experimental',models['experimental'])]:
            actual=train.rounded(prob)
            expected=np.array([self.output[field][s][k] for s,k in
                               zip([origin]*len(frame),frame.symbol)])
            np.testing.assert_allclose(actual,expected,rtol=0,atol=1e-6)


if __name__=='__main__':
    unittest.main()
