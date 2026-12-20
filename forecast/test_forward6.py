import tempfile,unittest
from pathlib import Path
from datetime import date,timedelta
from forecast.forward6 import freeze,evaluate,stamp,net100

class ForwardTest(unittest.TestCase):
    def test_first_issue_late_and_missing(self):
        days=[str(date(2026,1,1)+timedelta(days=i)) for i in range(22)]
        rows=[[i,100,101,99,100,2000,200000,0] for i in range(22)]
        t=dict(cal=days[:1],end=days[0],rev='test',built=stamp(days[0],16).isoformat(),firms={'A':dict(rows=rows[:1])})
        p={'A':dict(prob=.8,net=.01,momentum=.10)}
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)
            freeze(t,p,'v',path,stamp(days[0],17))
            freeze(t,p,'v',path,stamp(days[1],12))
            self.assertEqual(evaluate(t,'v',path)['pending'],1)
            freeze(t,p,'v',path/'late',stamp(days[1],11))
            t['cal']=days;t['firms']['A']['rows']=rows
            self.assertEqual(evaluate(t,'v',path/'late')['late'],1)
            results=evaluate(t,'v',path)['results']
            self.assertAlmostEqual(results[-1],.64)
            self.assertEqual(results[0],net100(100,100))
            self.assertLess(results[0],0)
            rows[10][7]=4
            self.assertEqual(evaluate(t,'v',path)['missing'],1)
            self.assertEqual(evaluate(t,'new',path)['other'],1)
