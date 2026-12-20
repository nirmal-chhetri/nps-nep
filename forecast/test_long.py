"""Offline time alignment and validation checks for long.py."""
from pathlib import Path
import unittest
import json
import hashlib
import sys
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import long as model
from net import returns


class LongChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out=json.loads((HERE/'long.json').read_bytes())
        cls.raw=(HERE/'vintage.json').read_bytes()
        cls.market=json.loads(cls.raw)

    def test_current_data_and_symbols(self):
        self.assertEqual(hashlib.sha256(self.raw).hexdigest(),self.out['input_sha256'])
        self.assertEqual(self.market['end'],self.out['asof'])
        self.assertEqual(self.market['hashes'][0],self.out['archive_sha256'])
        end=len(self.market['cal'])-1
        expected=set()
        for name,s in self.market['firms'].items():
            bars=s['rows'][-21:]
            if len(bars)==21 and bars[-1][0]==end and bars[0][0]==end-20 and all(
                abs(100*(y[4]/x[4]-1)-y[7])<=.020000001 for x,y in zip(bars,bars[1:])):
                expected.add(name)
        self.assertEqual(set(self.out['predictions']),expected)

    def test_quantiles_and_probabilities(self):
        for entries in self.out['predictions'].values():
            self.assertEqual(set(entries),set(map(str,model.HORIZONS)))
            for v in entries.values():
                self.assertEqual(len(v['direction']),3)
                self.assertGreaterEqual(min(v['direction']),0)
                self.assertAlmostEqual(sum(v['direction']),1.)
                self.assertEqual(len(v['returns']),51)
                self.assertEqual(v['returns'],sorted(v['returns']))
                self.assertGreater(min(v['returns']),-1)
                self.assertGreaterEqual(v['n'],v['days'])
                self.assertGreaterEqual(v['direction_days'],30)

    def test_saved_chronology_and_coverage(self):
        for h,r in self.out['report'].items():
            self.assertLessEqual(r['scored'],r['mature'])
            self.assertLessEqual(r['net_scored'],r['net_mature'])
            self.assertEqual(r['scored'],sum(b['n'] for b in r['calibration']))
            self.assertEqual(r['end'],self.market['cal'][-int(h)-1])
            for f in r['folds']:
                self.assertLess(f['y_trained_through'],f['origin'])
                self.assertLess(f['raw_trained_through'],f['origin'])

    def test_origin_timing_and_liquidity(self):
        n=41
        cube=np.tile(np.array([100.,120.,80.,100.,1000.,100000.,0.]),(n,1,1))
        idx=np.arange(n)+100
        cube[21,0,0]=95.
        cube[25,0,3]=110.
        cube[25,0,6]=10.
        cube[26,0,0]=104.
        cube[26,0,6]=100*(100/110-1)
        def first():
            return model.outcomes(model.prepare(idx,cube),5).iloc[0]
        v=first()
        self.assertEqual(v.day,20)
        self.assertEqual(v.y,2)
        self.assertAlmostEqual(v.raw,104/95-1)
        self.assertAlmostEqual(v.net,returns(95,104))
        cube[26,0,4]=999
        self.assertTrue(np.isnan(first().raw))
        self.assertEqual(first().y,2)
        cube[26,0,4]=1000
        cube[26,0,:4]=100.
        self.assertTrue(np.isnan(first().raw))
        cube[22,0,6]=8
        self.assertTrue(np.isnan(first().y))
        self.assertEqual(first().day,20)

    def test_no_immature_training_labels(self):
        x=pd.DataFrame({'day':np.arange(400),'group':0,'raw':np.arange(400.)/1000,'y':1.})
        a=model.fit(x,20,300)
        self.assertEqual(a['y'][0]['last'],279)
        self.assertEqual(a['raw'][0]['last'],278)
        x.loc[x.day>=280,'y']=2.
        x.loc[x.day>=279,'raw']=-.5
        b=model.fit(x,20,300)
        for key in ('y','raw'):
            np.testing.assert_array_equal(a[key][0]['values'],b[key][0]['values'])
        self.assertTrue(a['y'][1]['pooled'])
        self.assertFalse(a['y'][0]['pooled'])

    def test_future_changes_leave_groups_unchanged(self):
        n=82
        cube=np.tile(np.array([100.,120.,80.,100.,1000.,100000.,0.]),(n,2,1))
        prices=np.arange(n)+100
        before=model.prepare(prices,cube)[0]
        cube[50:]=np.nan
        prices[50:]=1.
        after=model.prepare(prices,cube)[0]
        pd.testing.assert_frame_equal(before[before.day<50],after)


if __name__=='__main__':
    unittest.main()
