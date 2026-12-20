"""Check the archived experimental and frequency forecasts against one later delayed snapshot."""
from pathlib import Path
import math,json
def check(snapshot):
    eligible=[]
    for r in snapshot['items']:
        assert r['time'][:10]==snapshot['date']>snapshot['origin']
        assert r['price']>0 and r['reference']>0
        if abs(r['reference']-r['close'])>.005:
            continue
        eligible.append((r,1+int(r['price']>r['reference'])-int(r['price']<r['reference'])))
    output={'n':len(eligible),'excluded':len(snapshot['items'])-len(eligible)}
    for key in ['frequency','experimental']:
        hits=0
        loss=0.
        for r,y in eligible:
            p=r[key]
            assert len(p)==3 and min(p)>=0 and math.isclose(sum(p),1)
            hits+=int(p.index(max(p))==y)
            loss+=sum((v-int(j==y))**2 for j,v in enumerate(p))
        output[key]={'correct':hits,'brier':loss/len(eligible)}
    return output
if __name__=='__main__':
    snapshot=json.loads(Path(__file__).with_name('first_check.json').read_bytes())
    output=check(snapshot)
    assert output==snapshot['result']
    print(json.dumps(output,indent=2))
