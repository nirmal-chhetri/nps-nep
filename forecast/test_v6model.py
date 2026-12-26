"""Local tests for the frozen V6 experiment. No download or write required."""
import json
import unittest
from hashlib import sha256
import numpy as np
import pandas as pd
if __package__:
    from . import v6model as m
else:
    import v6model as m


class Model(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.obj = json.loads(m.MODEL.read_bytes())
        cls.vintage = json.loads((m.HERE/'vintage.json').read_bytes())

    def test_costs_from_paper_js(self):
        for start,end,buy,sale in [(500,525,50297.85,51959.74),(110,100,11088.33,9917.57),
                                   (789.35,901.22,79390.74,88521.57),(5000,5000,502653.25,497253.45)]:
            self.assertAlmostEqual(m.returns(start,end),(sale-buy)/buy,places=12)

    def test_unmatured_outcomes_cannot_modify_weights(self):
        rng = np.random.default_rng(56)
        x = pd.DataFrame(rng.normal(size=(100,len(m.COLS))),columns=m.COLS)
        x['day'] = np.arange(100)
        x['net'] = rng.normal(size=len(x))
        dates = [str(i) for i in range(100)]
        a = m.training(x,80,dates)
        self.assertEqual(a['trained_through'],'79')
        x.loc[x.day+21>=80, m.COLS+['net']] = 100.
        self.assertEqual(a,m.training(x,80,dates))

    def test_features_only_see_history(self):
        _,idx,_,sectors,cube,*_ = m.train.read_bars(self.vintage)
        def frame(k):
            index,raw = idx[:k],cube[:k]
            x = m.features(m.long.prepare(index,raw)[0],index,raw,sectors)
            return x.loc[x.day==333,m.COLS]
        pd.testing.assert_frame_equal(frame(334),frame(360))

    def test_ranking_before_exclusion(self):
        x = pd.DataFrame(dict(day=[1]*11,fit=[9,9,9]+[0]*8,net=[np.nan]+[.2]*10))
        self.assertEqual(x[m.mark(x,'fit')].index.tolist(),[0,1])

    def test_peer_features_and_predictions_match_one_day_at_a_time(self):
        _,idx,_,sectors,cube,*_ = m.train.read_bars(self.vintage)
        origin = m.long.prepare(idx[-23:],cube[-23:])[0]
        x = m.features(origin,idx[-23:],cube[-23:],sectors)
        weights = self.obj['weights']
        prob,estimate = m.apply(x,weights)
        np.testing.assert_allclose(x.groupby('day')[m.COLS].mean(),0,atol=1e-12)
        for t in x.day.unique():
            mask = x.day==t
            one = m.apply(x[mask],weights)
            np.testing.assert_allclose(one[0],prob[mask],atol=1e-12)
            np.testing.assert_allclose(one[1],estimate[mask],atol=1e-12)
        # The day's peers include rows that will later be impossible to score.
        changed = origin.assign(net=np.where(origin.j%2,0,np.nan))
        second = m.features(changed,idx[-23:],cube[-23:],sectors)
        pd.testing.assert_frame_equal(x[m.COLS],second[m.COLS])

    def test_drivers_use_neutral_peer_ranks(self):
        _,idx,names,sectors,cube,*_ = m.train.read_bars(self.vintage)
        idx,cube = idx[-21:],cube[-21:]
        x = m.features(m.long.prepare(idx,cube)[0],idx,cube,sectors)
        weights = self.obj['weights']
        forecasts,drivers = m.latest(self.vintage, weights)
        self.assertEqual(drivers.keys(),forecasts.keys())
        for i in x.index[:5]:
            symbol = names[x.j[i]]
            self.assertEqual(len(drivers[symbol]),3)
            for name,change in drivers[symbol].items():
                neutral = x.copy()
                neutral.loc[i,'rank_'+name] = 0.
                self.assertAlmostEqual(forecasts[symbol]['net'] - m.apply(neutral,weights)[1][i],
                                       change,places=7)

    def test_predictions_and_dates(self):
        tape = self.vintage
        result = m.predict(tape)
        self.assertGreater(len(result),100)
        self.assertEqual(min(r['rank'] for r in result.values()),0)
        self.assertEqual(max(r['rank'] for r in result.values()),100)
        for r in result.values():
            self.assertTrue(0<=r['prob']<=1)
            self.assertTrue(np.isfinite(list(r.values())).all())
        with self.assertRaises(ValueError):
            m.predict(dict(tape,end='2020-01-01'))
        raw=(m.HERE.parent/'desk'/'market.json').read_bytes()
        if sha256(raw).hexdigest()==self.obj['input_sha256']:
            self.assertEqual(self.obj['predictions'],m.predict(json.loads(raw)))

    def test_report(self):
        r = self.obj['report']
        for fold in r['folds']:
            self.assertLess(fold['trained_through'],fold['start'])
        for name in ('top','all','momentum','v5','original'):
            group = r[name]
            self.assertEqual(group['scored']+group['missing'],group['issued'])
            self.assertLess(group['stress'],group['net'])
        self.assertEqual(sum(g['scored'] for g in r['calibration']),r['scored'])
        self.assertEqual(sum(f['all']['issued'] for f in r['folds']),r['issued'])
        self.assertLessEqual(r['profitable_calls'],r['profit_calls'])
        self.assertLessEqual(r['profitable_calls'],r['profitable_cases'])
        for name in ('prob','original_prob','base'):
            key={'prob':'brier','original_prob':'original_brier','base':'base_brier'}[name]
            self.assertAlmostEqual(r[key],sum(f['brier'][name]*f['all']['dates']
                                              for f in r['folds'])/r['dates'])


if __name__=='__main__':
    unittest.main()
