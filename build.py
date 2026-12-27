"""Offline build. Publish only the specified inputs and rendered HTML."""
from pathlib import Path
import json,zipfile,os,hashlib,sys,subprocess,shutil,math
from forecast import ledger,score,forward6
root=Path(__file__).resolve().parent
public=root/'public'
def read(name):
    return (root/name).read_text(encoding='utf8')
def encode(obj):
    return json.dumps(obj,separators=(',',':'),allow_nan=False).replace('<','\\u003c')
def research_inputs(issue=False):
    tape=(root/'desk/market.json').read_bytes()
    data=json.loads(tape)
    cutoff=data['end']
    f=json.loads(read('forecast/out.json'))
    check=json.loads(read('forecast/chart_check.json'))
    if check['inputs'] != f['report']['chart_features']:
        raise ValueError('The earlier chart comparison uses different forecast inputs.')
    f['earlier'] = dict(dates=check['dates'],scored=check['scored'],scores=check['scores'])
    net=json.loads(read('forecast/net.json'))
    digest=hashlib.sha256(tape).hexdigest()
    if not (f['report']['input_sha256']==digest==net['input_sha256'] and f['asof']==net['asof']==cutoff):
        raise ValueError('Re-train both forecast files on the current snapshot.')
    if list(f['experimental'])!=data['cal'][-101:] or list(net['predictions'])!=list(f['experimental']):
        raise ValueError('Evaluation calendars differ')
    for d,cases in net['predictions'].items():
        if cases.keys()!=f['experimental'][d].keys():raise ValueError('Unmatched company cohorts')
        for estimates in cases.values():
            if set(estimates)!={'3','5','10'} or any(not(0<=p<=1 and math.isfinite(r)) for p,r in estimates.values()):
                raise ValueError('Invalid probability or net return')
    for rep in net['report'].values():
        if any(fold['trained_through']>fold['origin'] or fold['origin']>cutoff for fold in rep['folds']):
            raise ValueError('Unexpected training date')
    node=shutil.which("node") or str(Path(sys.executable).resolve().parents[2]/"node/bin/node")
    comparison=json.loads(subprocess.check_output([node,str(root/'desk/policy.js')],cwd=root,timeout=120))
    if comparison['asof']!=cutoff:raise ValueError('Outdated replay comparison')
    if issue:ledger.issue(tape,f,net)
    history=ledger.records()
    verified=score.evaluate(data,history)
    trend=dict(archive=ledger.summary(),evaluation=verified)
    v5={name:json.loads(read('forecast/'+name+'.json')) for name in ['long','fund','macro','rank','reference']}
    v5['tape']=v5.pop('reference')
    if not all(v5[k]['asof']==v5['tape']['end'] for k in ['long','fund','macro','rank']):raise ValueError('Planner dates disagree')
    from forecast import adviser,sector
    experiments=sector.bundle(data,f['experimental'][cutoff])
    scenarios=adviser.bundle(data)
    if scenarios['group'].keys()!=f['experimental'][cutoff].keys():
        raise ValueError('Adviser and forecast eligibility disagree')
    return dict(adviser=scenarios,v6=dict(forward6.bundle(data,issue),sector=experiments),planner=v5,tape=data,forecast=f,net=net,replays=comparison,forward=trend)

def build(issue=False):
    bundle={name:json.loads(read('public/'+name+'.json')) for name in ['audit','studies','study','replay']}
    bundle['log']=read('public/replication.txt')
    bundle['protocol']=read('protocol.md')
    research=read('template.html').replace('@@PROFIT@@',read('profit_fragment.html')).replace('@@CSS@@',read('lab.css')).replace('@@JS@@',read('lab.js')).replace('@@JSON@@',encode(bundle))
    research=research.replace('<div class="bar"><div class="seg" id="windows"', '<a href="index.html" class="textlink" style="display:inline-block;margin-bottom:15px">← Open NEPSE Desk</a><div class="bar"><div class="seg" id="windows"')
    payload=research_inputs(issue)
    modules=['engine','technical','paper','strategy','policy','plot','main','netview','sandbox','portfolio','planner','future','simulation','six','adviser','connect']
    js='\n'.join(read('desk/'+f+'.js') for f in modules)
    home=read('desk/home.html').replace('@@PLAN@@',read('desk/planner.html')).replace('@@ROADMAP@@',read('desk/roadmap.html')).replace('@@CSS@@',read('desk/ui.css')).replace('@@JS@@',js).replace('@@PAYLOAD@@',encode(payload))
    extras=['desk/'+f for f in ['licenses/Baral.txt','licenses/Yonepse.txt','ui.css','home.html','market.py','market.json','evidence.md','feed.md','recheck.md','chart_checks.md','check_charts.py','verified.json','test_engine.js','test_technical.js','test_paper.js','test_strategy.js','paper.md','technical.md']+[f+'.js' for f in modules]]
    extras+=['forecast/'+f for f in ['README.md','protocol.md','extension.md','first_check.json','verify_check.py','out.json','train.py','test_train.py']]
    extras+=['forecast/chart_check.py','forecast/chart_check.json']
    extras+=['forecast/adviser.py','forecast/adviser.json','forecast/test_adviser.py','desk/test_adviser.js','desk/adviser.md']
    extras+=['forecast/'+f for f in ['sector.py','sector_study.py','sector.json','sector.md','rise_study.py',
             'rise.json','test_sector.py','research/sector_protocol.md']]
    extras+=['forecast/'+f for f in ['net.py','net.md','net.json','test_net.py','ledger.py','ledger.md','test_ledger.py','score.py','test_score.py']]
    extras+=['desk/'+f for f in ['test_settlement.js','settlement.md','policy.md','test_policy.js']]
    extras+=[str(p.relative_to(root)) for p in sorted(ledger.DEFAULT_DIR.glob('*.json')) if p.stem.isdigit()]
    extras+=['desk/future.md','desk/test_future.js','desk/planner.html','desk/test_portfolio.js','forecast/reference.json','forecast/vintage.json','forecast/rank.py','forecast/rank.json','forecast/V5.md']
    extras+=['forecast/'+k+ext for k in ('long','fund','macro') for ext in ('.py','.json','.md')]
    extras+=['forecast/test_'+k+'.py' for k in ('long','fund','macro')]
    extras+=['empirical/'+f for f in ['README.md','protocol.md','amendment.md','baral.md','baral_loader.py','experiment.py','results.json','test_experiment.py','verification.json','strict.py','strict.json']]
    extras+=['profitability.md','profit_fragment.html','profit_protocol.md','profit_audit.py','profit_cycles.csv','profit_offsets.csv','profit_results.json','verify_paths.js','path_results.json']
    extras+=['AGENTS.md','desk/test_six.js','ROADMAP.md','desk/roadmap.html']
    extras+=['RESEARCH.md','NEPSE-Research-Handoff.md']
    extras+=['forecast/research/'+name for name in (
        'README.md','literature.md','personal_adviser.md','results.svg','index_audit.py',
        'index_audit.json','share_audit.py','share_audit.json','test_audits.py',
        'final_protocol.md','final_test.py','test_final.py')]
    extras+=['forecast/research/final/'+name for name in (
        'README.md','results.json','daily.csv','decisions.csv','ranking.csv','main_trades.csv',
        'stress_trades.csv','raw_trades.csv','continuity_trades.csv','missed.csv',
        'distribution_audit.csv','reference_changes.csv')]
    extras+=['forecast/'+f for f in ['forward6.py','test_forward6.py','v6model.py','v6model.json','v6model.md','test_v6model.py','v6context.py','v6context.md','v6context.json','test_v6context.py']]
    extras+=[str(p.relative_to(root)) for p in sorted(forward6.ROOT.glob('????-??-??.json'))]
    files=['archive_audit.py','study.py','test_study.py','audit_nepse.py','sources.json','examples.json','protocol.md','build.py','serve.py','test_server.py','lab.css','lab.js','template.html','README.md','requirements.txt','public/study.json','public/replay.json','public/audit.json','public/studies.json','public/replication.txt']+extras
    with zipfile.ZipFile(root/'kit.part','w',compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr('nepse-research/desk/comparison.json',encode(payload['replays']))
        z.writestr('nepse-research/forecast/prospective.json',encode(payload['forward']))
        for f in files:z.write(root/f,'nepse-research/'+f)
        for f,data in [('index.html',home),('research.html',research)]:
            z.writestr('nepse-research/public/'+f,data.encode())
            (root/(f+'.part')).write_text(data,encoding='utf8')
    for src,dst in [('research.html.part','research.html'),('kit.part','research-kit.zip'),('index.html.part','index.html')]:
        os.replace(root/src,public/dst)
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--issue',action='store_true',help='Record the first dated forecast or a revision in the local archive.')
    build(parser.parse_args().issue)
