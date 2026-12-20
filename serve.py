"""Read-only research service. Quotes and daily refresh use fixed, public sources."""
import argparse,json,threading,time,os,subprocess,sys
from pathlib import Path
# The wake launcher starts with an empty proxy environment. Reuse the
# managed machine's declared outbound proxy and normal certificate trust.
policy=Path('/etc/codex/network-policy.json')
if policy.is_file() and not (os.getenv('https_proxy') or os.getenv('HTTPS_PROXY')):
    proxy=json.loads(policy.read_text()).get('http_proxy')
    if proxy:
        os.environ.setdefault('HTTPS_PROXY',proxy)
        os.environ.setdefault('HTTP_PROXY',proxy)
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit
from desk import market
from build import build,public
snap=market.ROOT/'market.json'
forecast=public.parent/'forecast'/'out.json'
netmodel=forecast.with_name('net.json')
lock=threading.Lock()
quote_lock=threading.Lock()
def summary():
    data=json.loads(snap.read_bytes())
    return dict(end=data['end'],rev=data['rev'],pending=False,error=False)
state=summary()
last_check=None
quotes=None
last_quotes=None
def update():
    global state
    try:
        rev=json.loads(market.read('https://api.github.com/repos/binayabaral/nepal-market-data/commits/main'))['sha']
        if rev!=state['rev']:
            data=market.snapshot(*market.getfiles())
            if data['end']<state['end']:raise ValueError('Daily archive regressed')
            # Some source commits only update files outside the chart panel.
            # If our panel is identical, keep the verified close and model.
            if data['end']==state['end']:
                previous=json.loads(snap.read_bytes())
                if (previous['index']==data['index'] and previous['cal']==data['cal'] and
                    previous['firms'].keys()==data['firms'].keys() and all(
                        all(f[k]==previous['firms'][symbol][k] for k in ('name','sector','rows'))
                        for symbol,f in data['firms'].items())):
                    return
            if data['audit']['matched']<.90*data['audit']['quoted']:
                raise ValueError('Insufficient overlap with the delayed source')
            context=forecast.with_name('v6context.json')
            old_context=context.read_bytes()
            old=snap.read_bytes()
            old_model=forecast.read_bytes()
            old_net=netmodel.read_bytes()
            try:
                market.save(data)
                subprocess.run([sys.executable,str(forecast.parent/'train.py'),'--input',str(snap),'--output',str(forecast)],check=True,timeout=240)
                subprocess.run([sys.executable,str(forecast.parent/'net.py'),'--input',str(snap),'--output',str(netmodel)],check=True,timeout=360)
                try:
                    subprocess.run([sys.executable,str(forecast.parent/'v6context.py')],check=True,timeout=90)
                except (OSError,subprocess.SubprocessError):
                    # A context outage must not block daily price-only forecasts.
                    context.write_bytes(old_context)
                build(issue=True)
            except Exception:
                context.write_bytes(old_context)
                snap.write_bytes(old)
                forecast.write_bytes(old_model)
                if netmodel.read_bytes()!=old_net:netmodel.write_bytes(old_net)
                raise
            with lock:state=summary()
    except Exception as error:
        print('Retained last daily snapshot.',str(error)[:180],flush=True)
        with lock:state['error']=True
    finally:
        with lock:state['pending']=False
def daily():
    global last_check
    with lock:
        now=time.monotonic()
        if not state['pending'] and (last_check is None or now-last_check>1800):
            state.update(pending=True,error=False)
            last_check=now
            threading.Thread(target=update,daemon=True).start()
        return dict(state)
def read_quotes():
    global quotes,last_quotes
    with quote_lock:
        now=time.monotonic()
        if last_quotes is None or now-last_quotes>300:
            last_quotes=now
            quotes=None
            rows=json.loads(market.read(market.BASE+'nepse_data.json',2500000))
            if not isinstance(rows,list) or len(rows)<150:raise ValueError('Thin feed')
            quotes=[{k:r.get(k) for k in ('symbol','ltp','last_updated','previous_close')} for r in rows if isinstance(r,dict) and not r.get('asset_type')=='open_ended_mutual_fund']
        if quotes is None:raise ValueError('Feed temporarily unavailable')
        return quotes
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):super().__init__(*args,directory=str(public),**kwargs)
    def end_headers(self):
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        super().end_headers()
    def send_head(self):
        path=urlsplit(self.path).path
        if path in ('/quotes.json','/session.json'):
            import io
            try:body=json.dumps(read_quotes() if path=='/quotes.json' else daily(),allow_nan=False).encode()
            except Exception:
                self.send_error(503,'Delayed feed unavailable')
                return
            self.send_response(200);self.send_header('Content-Type','application/json')
            self.send_header('Content-Length',str(len(body)));self.end_headers()
            return io.BytesIO(body)
        if path not in ('/','/index.html','/research.html','/research-kit.zip','/study.json','/studies.json','/audit.json','/replay.json','/replication.txt'):
            self.send_error(404)
            return
        return super().send_head()
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--port',default=3000,type=int)
    p.add_argument('--bind',default='127.0.0.1')
    a=p.parse_args()
    ThreadingHTTPServer((a.bind,a.port),Handler).serve_forever()
