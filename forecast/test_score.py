from datetime import datetime,timedelta
import unittest
from score import evaluate,net_return,outcome

class ForwardAudit(unittest.TestCase):
    def setUp(self):
        dates=[(datetime(2025,1,1)+timedelta(days=k)).date().isoformat() for k in range(16)]
        self.bars=[[k,300+k,304+k,298+k,300+k,1000,300000,0 if not k else 100/(299+k)] for k in range(16)]
        self.tape={'cal':dates,'firms':{'X':{'rows':self.bars}}}
        self.r=dict(origin=dates[0],issued_at=dates[0]+'T18:30:00+05:45',deadline=dates[1]+'T10:30:00+05:45',eligible=True,status='on_time',version=1,
                    experimental={'X':[.1,.02,.88]},series={'X':{'3':[.6,.01],'5':[.5,.01],'10':[.5,.04]}})
    def test_original_only(self):
        initial=evaluate(self.tape,[self.r,{**self.r,'version':2,'experimental':{'X':[.9,0,.1]}}])
        self.assertEqual(initial['accepted'],1)
        self.assertEqual(initial['scores']['direction']['accuracy'],1)
        self.assertEqual(initial['scores']['3']['mean'],net_return(301,304))
        self.assertEqual(initial['scores']['10']['mean'],net_return(301,311))
        self.assertLess(initial['scores']['3']['mean'],0)
    def test_pending(self):
        self.tape['cal']=self.tape['cal'][:5]
        q=evaluate(self.tape,[self.r])['scores']
        self.assertEqual(q['5']['pending'],1)
        self.assertEqual(q['3']['scored'],1)
    def test_exclusions(self):
        for args in [dict(eligible=False),dict(issued_at='2025-01-02T11:01:00+05:45'),dict(issued_at='2025-01-01T14:00:00+05:45'),dict(version=2)]:
            self.assertEqual(evaluate(self.tape,[dict(self.r,**args)])['accepted'],0)
        self.bars[1][5]=999
        self.assertEqual(evaluate(self.tape,[self.r])['scores']['3']['status'],{'unavailable':1})
        self.bars[1][5]=1234
        self.bars[3][7]=15
        self.assertEqual(evaluate(self.tape,[self.r])['scores']['3']['status'],{'interrupted':1})
        self.bars.pop(1)
        self.assertEqual(evaluate(self.tape,[self.r])['scores']['direction']['status'],{'missing':1})

if __name__=='__main__':unittest.main()
