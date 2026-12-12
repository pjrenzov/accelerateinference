"""Check an authenticated stream and the exact original process on port 8000."""
from pathlib import Path
import hashlib, json, subprocess, time, urllib.request

r=Path(__file__).resolve().parents[1]
old=Path.home()/'raon-experiments/20261211T163218Z'
state=json.loads((old/'restored-config.json').read_text())
def command(*args):return subprocess.check_output(args,text=True).strip()

pid=command('systemctl','show','raon-vllm','-p','MainPID','--value')
cmd=Path('/proc',pid,'cmdline').read_bytes()
unit=Path(command('systemctl','show','raon-vllm','-p','FragmentPath','--value'))
args=[a.decode() for a in cmd.split(b'\0') if a]
expected=state['argv_sha256']
assert hashlib.sha256(json.dumps(args).encode()).hexdigest()==expected, "original argv digest differs"
assert hashlib.sha256(unit.read_bytes()).hexdigest()==state['unit_sha256']
key=next(l.split('=',1)[1].strip().strip('"').strip("'") for l in (Path.home()/'raon-vllm/server.env').read_text().splitlines() if l.startswith('VLLM_API_KEY='))
def call(endpoint,body=None):
    data=None if body is None else json.dumps(body).encode()
    return urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8000'+endpoint,data=data,headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'}),timeout=150)
deadline=time.monotonic()+480
while time.monotonic()<deadline:
    try:
        with call('/health') as res:assert res.status==200
        break
    except OSError:time.sleep(3)
with call('/v1/models') as res: models=[m['id'] for m in json.load(res)['data']]
assert 'Raon-1-mini' in models
visible=done=False
body=dict(model='Raon-1-mini',messages=[{'role':'user','content':'Reply with ready.'}],max_tokens=8,temperature=0,chat_template_kwargs={'enable_thinking':False},stream=True)
with call('/v1/chat/completions',body) as res:
    for line in res:
        if not line.startswith(b'data:'):continue
        chunk=line[5:].strip()
        if chunk==b'[DONE]':done=True;break
        visible|=any(bool((c.get('delta',{}).get('content') or '').strip()) for c in json.loads(chunk).get('choices',[]))
assert visible and done
containers=command('sudo','-n',str(old/'bin/docker'),'-H','unix:///run/raon-exp.sock','ps','-q')
assert not containers
out=dict(utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),unit=command('systemctl','is-active','raon-vllm'),port=8000,model=models,slot_setting=args[args.index('--max-num-seqs')+1],argv_sha256=expected,unit_sha256=state['unit_sha256'],stream_completed=done,visible_content=visible,running_experiment_containers=0)
(r/'restoration.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out))
