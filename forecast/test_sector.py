"""Offline tests for the sector ranking and rise experiments."""
import json
import unittest

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from forecast import sector, sector_study as study, rise_study, train, v6model


class Sector(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((sector.HERE/'sector.json').read_bytes())
        cls.tape = json.loads((sector.HERE.parent/'desk'/'market.json').read_bytes())
        cls.chart = json.loads((sector.HERE/'out.json').read_bytes())['experimental'][cls.tape['end']]
        cls.dates,cls.idx,cls.names,cls.industries,cls.cube,*_ = train.read_bars(cls.tape)
        cls.x,cls.z = study.panel(cls.idx,cls.names,cls.industries,cls.cube)

    def test_direct_cost_and_label(self):
        x = self.x
        row = x[x.net.notna()].iloc[0]
        t, j = int(row.day), int(row.j)
        entry, exit_price = self.cube[[t+1,t+21],j,0]
        self.assertAlmostEqual(row.net,v6model.returns(entry,exit_price))
        self.assertAlmostEqual(row.stress,v6model.returns(entry,exit_price,.005))
        self.assertEqual(row.rise,float(self.cube[t+1,j,3] > self.cube[t,j,3]))
        self.assertTrue(x[x.day>=339].net.isna().all())
        self.assertTrue(x[x.day==359].rise.isna().all())

    def test_changed_future_does_not_move_prior_ranks_or_risk(self):
        t = 315
        f,z = study.panel(self.idx[:t+1],self.names,self.industries,self.cube[:t+1])
        cols = sector.RISE+['anchor','sector','industry','relative','j','state']
        pd.testing.assert_frame_equal(f[f.day==t][cols],self.x[self.x.day==t][cols])
        pd.testing.assert_frame_equal(z,self.z.loc[:t])
        self.assertTrue(f[f.day==t].net.isna().all())
        self.assertTrue(self.x[self.x.day==t].net.notna().any())
        expected = np.sqrt(np.mean(np.diff(np.log(self.idx[t:t+21]))**2))
        self.assertAlmostEqual(self.z.rms20.iloc[t+20],expected)

    def test_strict_maturity_purge(self):
        cut = 176
        x = self.x[self.x.day<200].copy()
        with threadpool_limits(limits=1):
            trained = sector.fit(x,self.z,self.dates,cut)
            x.loc[x.day+21>=cut,'net'] = 2.
            x.loc[x.day+1>=cut,'rise'] = 1.
            z = self.z.copy()
            z.loc[cut:,'rms20'] = 1.
            self.assertEqual(trained,sector.fit(x,z,self.dates,cut))
        self.assertLess(max(trained['through'].values()),self.dates[cut])

    def test_peer_median_and_net_anchor(self):
        x = self.x[self.x.day==359]
        for _,peers in x.groupby('industry'):
            np.testing.assert_allclose(peers.sector,peers.momentum.median())
            np.testing.assert_allclose(peers.relative,peers.momentum-peers.sector)
        pred = sector.score(x,self.data['weights'])
        self.assertAlmostEqual(pred.net.mean(),x.anchor.mean())
        self.assertTrue(pred.rise.between(0,1).all())

    def test_missing_trades_do_not_change_selection(self):
        x = pd.DataFrame(dict(day=[1]*11,net=[np.nan]+[.1]*10,score=[2,1,1]+[0]*8))
        self.assertEqual(x[study.top(x,'score')].index.tolist(),[0,1])
        self.assertEqual(len(x[study.top(x,'score',.2)]),3)
        self.assertFalse(study.top(x,'score',budget=0).any())

    def test_replay_matches_prior_research(self):
        r = self.data['report']
        original = json.loads(v6model.MODEL.read_bytes())['report']
        for k in ('issued','scored','dates'):
            self.assertEqual(r['net'][k],original[k])
        for key,base in [('v6','top'),('all','all'),('momentum','momentum')]:
            self.assertAlmostEqual(r['net']['groups'][key]['net'],original[base]['net'])
        self.assertEqual(r['recent']['same_calls']['models']['label']['hits'],2506)
        for fold in r['folds'].values():
            self.assertLess(max(fold['through'].values()),fold['start'])

    def test_rise_calibration_uses_only_prior_targets(self):
        f = self.x[self.x.day.between(280,300)].copy()
        inputs = sector.with_chart(f,np.tile([.4,.1,.5],(len(f),1)))
        inputs['target'] = inputs.day+1
        with threadpool_limits(limits=1):
            a = rise_study.fit(inputs,296)
            inputs.loc[inputs.target>=296,'rise'] = 1
            self.assertEqual(a,rise_study.fit(inputs,296))
        self.assertEqual(a['through'],295)

    def test_snapshot_and_calibration_alignment(self):
        bundle = sector.bundle(self.tape,self.chart)
        self.assertEqual(bundle['asof'],self.dates[-1])
        scores = bundle['predictions']
        self.assertEqual(set(self.chart),set(scores))
        self.assertEqual(sorted(v['rank'] for v in scores.values()),list(range(1,len(scores)+1)))
        for v in scores.values():
            self.assertTrue(0<v['adjusted']<1)
        with self.assertRaises(ValueError):
            sector.bundle(self.tape,{})
        report = bundle['report']
        self.assertAlmostEqual(report['recent']['models']['chart']['brier'],
                               report['adjusted']['top']['models']['chart']['brier'])
        for r in json.loads((sector.HERE/'rise.json').read_bytes())['annual'].values():
            self.assertLess(r['through'],r['start'])
            self.assertEqual(r['equal']['models']['pred']['selected'],r['equal']['models']['label']['selected'])


if __name__=='__main__':
    unittest.main()
