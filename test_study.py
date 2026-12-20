"""Unit and integration tests for the snapshot and the analytical time boundary."""
import json, tempfile, unittest
from pathlib import Path
import numpy as np
import pandas as pd
from study import ROOT, FULL, panel, fit_period, losses, boot, archive, within_date_auc

def toy():
    rows=[]
    dates=pd.date_range('2017-01-01', periods=100)
    for j,s in enumerate('XYZ'):
        p=100
        for n,t in enumerate(dates):
            c=p + (n+j)%3 - 1
            rows.append(dict(date=t,symbol=s,sector='Test',name=s,close=c,ref=p,high=c+1,low=c-1,
                           volume=100+n+j,trades=3+n,diff=c-p))
            p=c
    return pd.DataFrame(rows)

class TimeChecks(unittest.TestCase):
    def test_absence_is_not_flat(self):
        d=toy()
        d=d.drop(index=50)
        p,_=panel(d)
        row=p[(p.symbol=='X') & (p.target_date==pd.Timestamp('2017-02-20'))].iloc[0]
        self.assertEqual(row.status,'absent')
        self.assertTrue(np.isnan(row.y))
        self.assertTrue((p.y==1).any())
        self.assertFalse(((p.symbol=='X') & p.date.eq('2017-02-21')).any())

    def test_changed_reference(self):
        d=toy()
        d.loc[50,'ref']-=1
        d.loc[50,'diff']+=1
        p,_=panel(d)
        row=p[(p.symbol=='X') & p.target_date.eq('2017-02-20')].iloc[0]
        self.assertEqual(row.status,'reference')
        self.assertTrue(np.isnan(row.y))

    def test_future_does_not_change_earlier_forecast(self):
        d=toy()
        original,_=panel(d)
        cutoff=pd.Timestamp('2017-03-15')
        d.loc[d.date>cutoff,['volume','low','close','ref','diff','high','trades']] *= 2
        d.loc[(d.date>cutoff)&(d.symbol=='X'),'close']=0
        altered,_=panel(d)
        a=original[original.date<=cutoff]
        b=altered[altered.date<=cutoff]
        pd.testing.assert_frame_equal(a[FULL+['symbol','date']],b[FULL+['symbol','date']])
        x=fit_period(original,'2017-03-16','2017-03-16')[0]
        y=fit_period(altered,'2017-03-16','2017-03-16')[0]
        self.assertFalse(x.y.equals(y.y))
        self.assertEqual(len(x),3)
        np.testing.assert_allclose(x.filter(regex='(shared|company|frequency)[0-2]$'),
                                   y.filter(regex='(shared|company|frequency)[0-2]$'),rtol=0,atol=1e-12)
    def test_duplicate_and_conflict(self):
        d=toy()
        bad=d.iloc[[50]].copy()
        bad['close']=bad['close']+1
        x,log=panel(pd.concat([d,d.iloc[[52]],bad]))
        self.assertEqual(log['exact_duplicates'],1)
        self.assertEqual(log['conflicts'],2)
        self.assertTrue(x[(x.symbol=='X')&x.target_date.eq('2017-02-20')].y.isna().all())

    def test_scores(self):
        a,b=losses(np.array([0,1,2]),np.array([[.25,.25,.5],[.05,.8,.15],[.1,.3,.6]]))
        np.testing.assert_allclose(a,[.875,.065,.26])
        np.testing.assert_allclose(b,[4/9,np.nan,1/49])
        np.testing.assert_allclose(boot(np.ones(68)*.036,10),[.036,.036])

    def test_rank_ties_and_excluded_days(self):
        q=pd.DataFrame(dict(target_date=[1,1,1,1,2,2,3,3],y=[2,0,0,1,2,2,2,0]))
        q['company2']=[.6,.6,.3,.8,.5,.6,.2,.4]
        q['company0']=1-q.company2
        q['frequency0']=q['frequency2']=.5
        q['shared0']=q.company2
        q['shared2']=q.company0
        report=within_date_auc(q)
        self.assertEqual(report['dates'],2)
        self.assertEqual(report['means'],dict(frequency=.5,shared=.625,company=.375))

    def test_hash_rejection(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t)/'dinkarregmi.zip').write_bytes(b'wrong')
            with self.assertRaises(ValueError): archive(t,'dinkarregmi')

class PublishedSnapshot(unittest.TestCase):
    def test_consistency(self):
        s=json.loads((ROOT/'public'/'study.json').read_text())
        self.assertEqual(len(s['folds']),14)
        for k in s['folds']+[s['external']['fit']]:
            self.assertLessEqual(k['matured'],k['origin'])
            self.assertLess(k['origin'],k['first'])
        for group in ['test','development','external']:
            q=s[group]
            self.assertEqual(q['n'],sum(q['classes']))
            self.assertEqual(q['issued'],sum(q['status'].values()))
            for table in q['calibration'].values():
                self.assertEqual(sum(x['n'] for x in table),q['n'])
            for name,l in q['intervals'].items():
                self.assertAlmostEqual(l['delta'],q['scores'][name]-q['scores']['company_'+name.split('_')[1]])
            if group=='external':continue
            folds=[z for k,z in s['quarterly'].items() if (k[:4]>='2021')==(group=='test')]
            self.assertEqual(sum(z['n'] for z in folds),q['n'])
            for m in q['scores']:
                self.assertAlmostEqual(sum(z['scores'][m]*z['dates'] for z in folds)/q['dates'],q['scores'][m])
        self.assertEqual(sum(c['scored'] for c in s['coverage']),s['test']['n'])
        self.assertEqual(sum(c['scored']>0 for c in s['coverage']),s['test']['symbols'])
        self.assertEqual((s['test']['n'],s['external']['n']),(63329,19945))
        self.assertLess(s['test']['intervals']['shared_move']['blocks']['10'][1],0)
        self.assertLess(s['external']['intervals']['frequency_move']['blocks']['10'][1],0)

    def test_replay_outcomes_and_rank(self):
        r=json.loads((ROOT/'public/replay.json').read_text())
        s=json.loads((ROOT/'public/study.json').read_text())
        stats=s['test']
        self.assertEqual(len(r),357)
        self.assertEqual(sum(len(c) for _,_,c in r),stats['issued'])
        totals=np.zeros(6,int)
        acc=[]
        auc=[]
        for origin,target,cases in r:
            self.assertLess(origin,target)
            x=np.array(cases)
            self.assertEqual(len(set(x[:,0])),len(x))
            self.assertTrue((x[:,0]>=0).all() and (x[:,0]<len(s['coverage'])).all())
            self.assertTrue((x[:,1:3]>=0).all() and (x[:,1:3].sum(axis=1)<=10000).all())
            self.assertTrue((x[:,5]>0).all() and (x[:,6]>=0).all())
            y=x[:,4]
            totals+=np.bincount(y,minlength=6)
            if (y<3).any():acc.append((x[y<3,3]==y[y<3]).mean())
            if (y==2).any() and (y==0).any():
                up=x[y==2]
                down=x[y==0]
                comparisons=up[:,2,None]*down[None,:,1]-up[:,1,None]*down[None,:,2]
                auc.append(.5+.5*np.sign(comparisons).mean())
        self.assertEqual(totals.tolist(),stats['classes']+[stats['status'][k] for k in ('absent','invalid','reference')])
        self.assertEqual((len(acc),len(auc)),(stats['dates'],stats['ranking']['dates']))
        self.assertAlmostEqual(np.mean(acc),stats['scores']['company_acc'])
        self.assertAlmostEqual(np.mean(auc),stats['ranking']['means']['company'],delta=.00002)

    def test_source_comparisons(self):
        d=json.loads((ROOT/'public'/'audit.json').read_text())
        self.assertEqual((d['pairs'],d['changed'],d['flips']),(45750,108,60))
        self.assertEqual(sum(x['n'] for x in d['ltp']),48350)
        self.assertEqual(sum(x['raw'] for x in d['sources'].values()),48425 + 201115 + 347839 + 497113)
        self.assertEqual(sum(x['same']+x['conflicts']-x['common'] for x in d['joins']),0)

if __name__=='__main__':unittest.main()
