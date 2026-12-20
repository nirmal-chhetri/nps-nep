"""Offline unit tests and independent reconciliation of the published experiment."""
from datetime import date
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys
import unittest
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import experiment as exp
from baral_loader import aligned


class ScreenChecks(unittest.TestCase):
    def setUp(self):
        self.closes = np.arange(1.,51.)[:,None] + np.arange(7.)[::-1][None,:]
        self.amount = np.full((50,7),1e6)
        self.issues = np.zeros((50,7),dtype=int)

    def test_strict_filter_and_stable_ties(self):
        selected, eligible, n = exp.choose(self.closes,self.amount,self.issues)
        self.assertEqual((n,len(eligible)), (7,7))
        self.assertEqual(list(selected),[6,5,4,3,2])
        same = np.repeat(self.closes[:,:1],7,axis=1)
        self.assertEqual(list(exp.choose(same,self.amount,self.issues)[0]), [0,1,2,3,4])
        self.assertEqual(len(exp.choose(np.ones_like(same),self.amount,self.issues)[0]),0)

    def test_window_boundaries(self):
        self.issues[0,0] = 3      # Outside-window reference break.
        self.issues[0,1] = 1      # Missing first close.
        self.issues[1,2] = 3      # First in-window link breaks.
        self.issues[-1,3] = 2     # Invalid decision close.
        self.amount[-20,4] -= 1
        self.amount[-21,5] -= 1  # Outside turnover window.
        self.closes[-21,6] = self.closes[-1,6]  # Exactly zero momentum.
        selected,eligible,_ = exp.choose(self.closes,self.amount,self.issues)
        self.assertEqual(list(eligible),[0,5,6])
        self.assertEqual(list(selected),[5,0])

    def test_delayed_entry_and_exit(self):
        c = np.full((12,1),100.)
        c[1] = 105.
        c[11] = 115.5
        h = exp.holding(c,np.zeros_like(c,dtype=int),[0],5)
        self.assertAlmostEqual(h['gross'],.02)
        self.assertAlmostEqual(exp.net([h],.01)[0],.018)
        c[1] = 110.
        self.assertEqual(exp.holding(c,np.zeros_like(c,dtype=int),[0],5,True)['entered'],0)

    def test_failures_keep_original_weights(self):
        c = np.full((12,5),100.)
        i = np.zeros_like(c,dtype=int)
        i[1,0],i[3,1],i[11,2] = 1,3,2
        c[-1,3]=110
        r = exp.holding(c,i,range(5),5)
        self.assertEqual((r['entered'],r['resolved'],r['unresolved']), (4,2,2))
        self.assertEqual(r['failures'],{'entry_absent':1,'held_reference':1,'held_invalid':1})
        self.assertAlmostEqual(exp.net([r],.01)[0],.012)
        self.assertAlmostEqual(exp.net([r],.01,-.3)[0],-.108)

    def test_baral_proxy(self):
        a = aligned(np.array([102.,102.,102.,102.]), np.array([100.,100.,100.,np.nan]),
                    np.array([2.,2.02,2.021,2.]))
        self.assertEqual(list(a),[True,True,False,False])

    def test_dedup_and_placeholder_date(self):
        d = pd.DataFrame([
            [1,'ABC',100], [1,'ABC',100], [2,'ABC',100], [2,'ABC',101],
            [3,'NAN', np.nan], [4,'ABC',100], [5,'ABC',100]],columns=['day','symbol','close'])
        d['date']=pd.to_datetime('2026-01-'+d.day.astype(str))
        d['sector']='Example'
        d['high'],d['low']=102.,98.
        for k in ('volume','ref','trades','amount'): d[k]=d.close
        d['diff']=0.
        cal,_,_,issues,audit=exp.prepare(d,'2026-01-01','2026-01-05')
        self.assertEqual(len(cal),4)
        self.assertEqual(list(issues[:,0]),[3,1,3,0])
        self.assertEqual((audit['conflicting_rows'],audit['duplicates']),(2,1))

    def test_bootstrap_and_drawdown(self):
        self.assertIsNone(exp.paired(np.ones(9))['interval'])
        self.assertEqual(exp.paired(np.zeros(13))['interval'],[0.,0.])
        self.assertAlmostEqual(exp.stats(np.array([-.3,.5,-.1]))['max_drawdown'],-.3)


class SavedResults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results=json.loads((HERE/'results.json').read_text())

    def test_protocol_files(self):
        for name in ('protocol','amendment','baral'):
            digest=hashlib.sha256((HERE/(name+'.md')).read_bytes()).hexdigest()
            self.assertEqual(digest,self.results['protocol'][name+'_sha256'])

    def test_original_two_samples_unchanged(self):
        for key, expected in {
            'regmi':'ad6cf75e183bb708e18e98d34561b858d01b24983c500404d7bf58c85039240f',
            'sapkota':'93d39711956b96f62089242c1e647bc2a4fc886eb6805ed71c421f2737a0aee8'
        }.items():
            payload=json.dumps(self.results['samples'][key],sort_keys=True).encode()
            self.assertEqual(hashlib.sha256(payload).hexdigest(),expected)

    def test_timing_and_accounting(self):
        for key,s in self.results['samples'].items():
            self.assertEqual(len(s['periods']),s['cycles'])
            prev=None
            for row in s['periods']:
                self.assertLess(row['decision'],row['entry'])
                self.assertLess(row['entry'],row['exit'])
                if prev: self.assertEqual(prev,row['entry'])
                prev=row['exit']
                self.assertEqual(row['calendar_days'],(date.fromisoformat(row['exit']) -
                                                      date.fromisoformat(row['entry'])).days)
                self.assertEqual(row['screen']['planned'],min(5,row['signals']))
                for m in ['screen','eligible']:
                    arm=row[m]
                    self.assertEqual(arm['planned'],arm['resolved']+sum(arm['failures'].values()))
                    self.assertEqual(arm['entered'],arm['resolved']+arm['unresolved'])
                    self.assertLessEqual(arm['planned'],arm['slots'])
                    self.assertAlmostEqual(arm['exposure'],arm['entered']/max(1,arm['slots']))
            self.assertEqual(s['dates']['last_exit'],prev)

    def test_aggregate_returns_from_saved_periods(self):
        for s in self.results['samples'].values():
            for key,rate in exp.COSTS.items():
                means={}
                for m in ('screen','eligible'):
                    r=s[m]['by_cost'][key]
                    returns=[p[m]['gross']-rate*p[m]['exposure'] for p in s['periods']]
                    means[m]=statistics.mean(returns)
                    growth=peak=1.
                    minimum=0.
                    for x in returns:
                        growth*=1+x
                        peak=max(peak,growth)
                        minimum=min(minimum,growth/peak-1)
                    self.assertAlmostEqual(growth-1,r['cumulative'])
                    self.assertAlmostEqual(means[m],r['mean'])
                    self.assertAlmostEqual(minimum,r['max_drawdown'])
                    self.assertAlmostEqual(min(returns),r['worst'])
                self.assertAlmostEqual(means['screen']-means['eligible'],
                                       s['comparison'][key]['eligible']['delta'])
                self.assertEqual(s['cash']['by_cost'][key]['cumulative'],0.)


if __name__ == '__main__':
    unittest.main()
