import unittest
from datetime import datetime
try:
    from . import fund
except ImportError:
    import fund

class FundamentalTests(unittest.TestCase):
    def setUp(self):
        self.cut = datetime.fromisoformat('2026-12-17T16:00:00+05:45')
        self.market = dict(end='2026-12-17',cal=['2026-12-15','2026-12-16','2026-12-17'],firms={})
        self.data = []
        self.messages = []
        for i in range(6):
            sym = str(i)
            self.market['firms'][sym] = dict(sector='Banks', rows=[[k,1,1,1,100,100,1,0] for k in range(3)])
            r = dict(type='Quarterly Report',fy_nepali='2083-2084',quarter='First Quarter',
                     eps=i,net_worth_per_share=100,documents=[dict(submitted_date='2026-12-16')])
            self.data.append(dict(symbol=sym,reports=[r]))

    def result(self):
        return fund.build(self.market,self.data,self.messages,dict(records=[]),self.cut)['firms']

    def test_ties_and_losses(self):
        self.data[0]['reports'][0]['eps']=-1
        f=self.result()
        self.assertEqual(f['0']['score'],25)
        self.assertEqual(f['5']['score'],75)

    def test_cutoff(self):
        for i,d in enumerate(['2026-12-17','2026-12-18',None]):
            self.data[i]['reports'][0]['documents'].append(dict(submitted_date=d))
        f=self.result()
        self.assertTrue(all(f[str(i)]['date'] is None for i in range(3)))
        self.assertTrue(all(x['score'] is None for x in f.values()))

    def test_adjustment(self):
        base=dict(title='Price Adjusted',body='Rs. 54 from Rs. 57')
        self.messages=[dict(base,symbol=str(i),publishedAt='2026-12-17T16:00:0'+str(i)) for i in (0,1)]
        f=self.result()
        self.assertIsNone(f['0']['score'])
        self.assertEqual(f['0']['actions'][0]['prior'],57)
        self.assertEqual(f['1']['actions'],[])
        self.assertEqual(f['1']['peers'],5)

    def test_period_and_sector(self):
        self.market['firms']['0']['sector']='Other'
        self.data[1]['reports'][0]['quarter']='Second Quarter'
        f=self.result()
        self.assertEqual(f['2']['peers'],4)
        self.assertIsNone(f['3']['score'])

    def test_unusable_bars_and_statements(self):
        self.market['firms']['0']['rows'][2][-1]=1.0
        self.market['firms']['1']['rows'].pop(1)
        self.market['firms']['2']['rows'].pop()
        self.data[3]['reports'][0]['net_worth_per_share']=0
        self.data[4]['reports'][0]['documents'][0]['submitted_date']='2025-10-01'
        self.data[5]['reports']*=2
        f=self.result()
        self.assertEqual(len(set(v['reason'] for v in f.values())),6)
        self.assertTrue(all(v['score'] is None for v in f.values()))

    def test_snapshot_date(self):
        self.cut=self.cut.replace(day=16)
        with self.assertRaises(ValueError):
            self.result()

if __name__=='__main__':
    unittest.main()
