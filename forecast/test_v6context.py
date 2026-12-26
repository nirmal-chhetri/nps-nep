import json
import unittest
from hashlib import sha256
try:
    from . import v6context as ctx
except ImportError:
    import v6context as ctx

class ContextChecks(unittest.TestCase):
    def setUp(self):
        self.market=dict(end='2026-12-18',built='2026-12-18T16:00:00+05:45',cal=['2026-12-18'],firms={'ABC':{}})
        self.msg=dict(symbol='ABC',id=5,publishedAt='2026-12-18T09:30:00Z',title='Dividend update')
        self.data=dict(exchange=[],disclosure=[self.msg],financials=[])
        self.obs='2026-12-18T15:30:00+05:45'
    def run_case(self):
        return ctx.build(self.market,self.data,self.obs,'https://mirror/')['firms']['ABC']
    def test_future_commit(self):
        self.obs='2026-12-18T16:00:01+05:45'
        with self.assertRaises(ValueError):
            self.run_case()
    def test_clock_and_symbol(self):
        self.data['disclosure'] += [dict(self.msg,id=6,symbol='ABC1'),dict(self.msg,id=7,symbol=None)]
        for i,t in enumerate(['2026-12-18T15:30:01','2026-12-18',None,'2026-11-18T15:59:59']):
            self.data['disclosure'].append(dict(self.msg,id=20+i,publishedAt=t))
        rows=self.run_case()['events']
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['published'],'2026-12-18T15:15:00+05:45')
    def test_order_duplicate_and_kind(self):
        self.data['disclosure'].append(self.msg.copy())
        self.data['exchange']=[dict(self.msg,title='Price Adjusted - ABC',publishedAt='2026-12-18T15:20:00')]
        x=self.run_case()
        self.assertTrue(x['adjustment'])
        self.assertEqual([e['category'] for e in x['events']],['Price adjustment','Dividend or bonus'])
    def test_unsafe_attachment(self):
        self.msg['documents']=[dict(fileUrl='javascript:throw()'),dict(submittedDate='2026-12-19',
            fileUrl='https://www.nepalstock.com.np/api/nots/security/fetchFiles?fileLocation=test.pdf')]
        self.assertEqual(self.run_case()['events'][0]['url'],'https://mirror/notify/disclosures.json')
    def test_frozen(self):
        d=json.loads((ctx.HERE/'v6context.json').read_bytes())
        self.assertEqual(d['source']['market_sha256'],sha256(ctx.MARKET.read_bytes()).hexdigest())
        self.assertLessEqual(ctx.stamp(d['observed']),ctx.stamp(d['cutoff']))
        for x in d['firms'].values():
            self.assertTrue(x['fund']['date'] is None or x['fund']['date']<d['asof'])
            self.assertEqual(x['adjustment'],any(a['category']=='Price adjustment' for a in x['events']))
            for e in x['events']:
                self.assertLessEqual(ctx.stamp(e['published']),ctx.stamp(d['observed']))
                self.assertTrue(e['url'].startswith('https://'))
if __name__=='__main__':
    unittest.main()
