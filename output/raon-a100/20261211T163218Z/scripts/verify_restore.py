"""Check original service status, model listing and a real authenticated stream."""
import json,os,subprocess,time,urllib.request
from pathlib import Path
R=Path(__file__).resolve().parent.parent
v=Path.home()/'raon-vllm'
key=next(l.split('=',1)[1].strip().strip('"').strip("'") for l in (v/'server.env').read_text().splitlines() if l.startswith('VLLM_API_KEY='))
def call(path,body=None,timeout=5):
    return urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8000'+path,data=json.dumps(body).encode() if body else None,headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'}),timeout=timeout)
deadline=time.monotonic()+480
while True:
    try:
        with call('/health') as r: assert r.status==200
        break
    except Exception:
        if time.monotonic()>deadline:raise
        time.sleep(3)
with call('/v1/models') as resp: models=[m['id'] for m in json.load(resp)['data']]
assert 'Raon-1-mini' in models
body=dict(model='Raon-1-mini',messages=[{'role':'user','content':'Reply with the single word ready.'}],chat_template_kwargs={'enable_thinking':False},temperature=0,max_tokens=8,stream=True)
visible=done=False
with call('/v1/chat/completions',body,timeout=180) as resp:
    for line in resp:
        if not line.startswith(b'data:'):continue
        part=line[5:].strip()
        if part==b'[DONE]':done=True;break
        for ch in json.loads(part).get('choices',[]):visible|=bool((ch.get('delta',{}).get('content') or '').strip())
assert done and visible
def command(args):return subprocess.check_output(args,text=True).strip()
state=dict(checked_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),models=models,original_port=8000,visible=visible,completed=done,
    unit=command(['systemctl','show','raon-vllm','-p','ActiveState,SubState,UnitFileState,MainPID,User']),gpu=command(['nvidia-smi','--query-gpu=uuid,memory.used,temperature.gpu','--format=csv,noheader']),
    images=command(['sudo','-n',str(R/'bin/docker'),'-H','unix:///run/raon-exp.sock','image','inspect','raon-exp-base:20261211','raon-exp-prof:20261211','--format','{{.Id}} {{.RepoTags}}']),
    experiment_containers=command(['sudo','-n',str(R/'bin/docker'),'-H','unix:///run/raon-exp.sock','ps','-q']))
assert not state['experiment_containers']
print(json.dumps(state,indent=2))
