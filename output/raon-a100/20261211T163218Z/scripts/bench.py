"""A loopback, open-loop streaming client for the Raon A100 experiment."""
import asyncio, aiohttp, argparse, hashlib, json, math, random, gzip, subprocess, time
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parent.parent
URL="http://127.0.0.1:18000"
clock=time.time
CAP=32
key=next(l.split("=",1)[1].strip().strip('"').strip("'") for l in (Path.home()/"raon-vllm/server.env").read_text().splitlines() if l.startswith("VLLM_API_KEY="))
headers={"Authorization":"Bearer "+key}
pool=[json.loads(l) for l in (R/'schedule.jsonl').read_text().splitlines()]
def save(path,v):
    path.write_text(json.dumps(v,indent=2))
def emit(path,v):
    with path.open('a') as f: f.write(json.dumps(v)+'\n')
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def quant(vals,q):
    return float(np.percentile(vals,q)) if vals else None
def make_plan(stage,rate,n,mode='short',burst=None):
    rng=random.Random(int(digest(stage)[:16],16))
    ns=list(range(2300)); nl=list(range(2300,2600)); rng.shuffle(ns); rng.shuffle(nl)
    rows=[]; t=0
    for i in range(n):
        phase='steady'; thisrate=rate; probe=False
        if burst:
            low,high,leading,heavy=burst
            phase='before' if i<leading else 'overload' if i<leading+heavy else 'return'
            thisrate=high if phase=='overload' else low
            probe=i==leading+heavy//2
        long=mode=='mixed' and i%5==2
        idx=nl.pop() if long else ns.pop()
        diag=probe or mode=='diagnostic'
        rid='rp'+('feed'+digest(f'{stage}-{i}')[:28] if diag else digest(f'{stage}-{i}')[:32])
        rows.append(dict(i=i,offset=t,rate=thisrate,phase=phase,index=idx,id=rid,diag=diag,limit=2 if diag else 256 if mode=='longreply' else 64))
        t+=1/thisrate
    return rows
async def scrape(client,done,folder):
    with gzip.open(folder/'metrics.jsonl.gz','wt') as m, (folder/'gpu.csv').open('w') as g:
        it=0
        while not done.is_set():
            ts=clock()
            try:
                async with client.get(URL+'/metrics',timeout=aiohttp.ClientTimeout(total=3)) as resp:
                    m.write(json.dumps([ts,resp.status,await resp.text()])+'\n')
                if it%4==0:
                    proc=await asyncio.create_subprocess_exec('nvidia-smi','--query-gpu=uuid,utilization.gpu,memory.used,temperature.gpu,power.draw','--format=csv,noheader,nounits',stdout=asyncio.subprocess.PIPE)
                    out,_=await proc.communicate()
                    g.write(str(ts)+','+out.decode().strip()+'\n')
            except Exception as e: m.write(json.dumps([ts,0,type(e).__name__])+'\n')
            it+=1
            try: await asyncio.wait_for(done.wait(),timeout=max(.01,.5-(clock()-ts)))
            except asyncio.TimeoutError: pass
async def run(a):
    if a.leading and a.stage.startswith('burst'):
        baseline=R/'results/baseline'
        lo=json.loads((baseline/'boundary.json').read_text())['pass']
        tested=[json.loads(f.read_text()) for f in baseline.glob('short-*/summary.json')]
        rates={s['rate'] for s in tested if s['tt95'] and s['tt95']>1 and s['missed']==0 and s['errors']==0}
        crowded=[rate for rate in rates if rate>=1.2*lo]
        # Choose a demonstrated breach with enough queue growth for the trace but no client drops.
        if crowded or rates: a.rate=min(crowded or rates,key=lambda rate:abs(rate-1.4*lo))
        a.low=lo/2; a.leading=8; a.heavy=48; a.n=80
    folder=R/'results'/a.image/a.stage
    folder.mkdir(parents=True,exist_ok=False)
    burst=([a.low,a.rate,a.leading,a.heavy] if a.leading else None)
    plan=make_plan(a.stage,a.rate,a.n,a.mode,burst)
    save(folder/'plan.json',plan)
    done=asyncio.Event(); rows=[]; active=set()
    limit=aiohttp.ClientTimeout(total=90)
    async with aiohttp.ClientSession(headers=headers,timeout=limit,connector=aiohttp.TCPConnector(limit=CAP+5)) as client:
        monitor=asyncio.create_task(scrape(client,done,folder))
        async with client.get(URL+'/v1/models') as resp:
            resp.raise_for_status()
            models=await resp.json(); assert 'Raon-1-mini' in [m['id'] for m in models['data']]
        start=clock()+.6; origin=asyncio.get_running_loop().time()+.6
        def record(r):
            rows.append(r); emit(folder/'requests.jsonl',r)
        async def one(p):
            item=pool[p['index']]; sent=clock()
            r={**p,'scheduled':start+p['offset'],'sent':sent,'first':None,'last_content':None,'status':'incomplete','chunks':0,'usage':{},'expected_prompt':item['expected_tokens']}
            marker=R/'data'/a.image/'db'/('diagnostic-'+p['id']) if p['diag'] and a.capture else None
            if marker: marker.touch(); emit(folder/'events.jsonl',{'event':'marker_on','ts':clock(),'id':p['id']})
            try:
                # A stage-specific prefix avoids exact cross-stage prefix-cache hits.
                words=item['text'].split(' ',5)
                words[:5]=random.Random(digest(a.stage+str(p['i']))).choices('north south east west red blue gold gray black white pink brown wet dry soft hard round tall long short'.split(),k=5)
                body=dict(model='Raon-1-mini',messages=[dict(role='user',content=' '.join(words))],temperature=0,stream=True,stream_options={'include_usage':True},chat_template_kwargs={'enable_thinking':False},max_tokens=p['limit'],ignore_eos=True)
                async with client.post(URL+'/v1/chat/completions',json=body,headers={'X-Request-Id':p['id']}) as resp:
                    r['http']=resp.status
                    if resp.status!=200: r['status']='http_error'; r['detail']=(await resp.text())[:350]
                    else:
                        async for line in resp.content:
                            if not line.startswith(b'data:'): continue
                            raw=line[5:].strip()
                            if raw==b'[DONE]':
                                r['status']='ok' if r['first'] else 'empty'; break
                            chunk=json.loads(raw)
                            if chunk.get('error'): r['status']='stream_error'; break
                            if chunk.get('usage'): r['usage']=chunk['usage']
                            for choice in chunk.get('choices',[]):
                                if (choice.get('delta',{}).get('content') or '').strip():
                                    ts=clock()
                                    if r['first'] is None: r['first']=ts
                                    r['last_content']=ts; r['chunks']+=1
            except asyncio.TimeoutError: r['status']='timeout'
            except Exception as e: r['status']=type(e).__name__
            finally:
                r['end']=clock()
                if marker: marker.unlink(missing_ok=True); emit(folder/'events.jsonl',{'event':'marker_off','ts':clock(),'id':p['id']})
                record(r)
        for p in plan:
            await asyncio.sleep(max(0,origin+p['offset']-asyncio.get_running_loop().time()))
            if len(active)>=CAP:
                record({**p,'scheduled':start+p['offset'],'status':'missed','end':clock()}); continue
            task=asyncio.create_task(one(p)); active.add(task); task.add_done_callback(active.discard)
        if active: await asyncio.gather(*active)
        end=clock()
        await asyncio.sleep(1.25); done.set(); await monitor
    sent=[r for r in rows if 'sent' in r]; ok=[r for r in rows if r['status']=='ok']
    tt=[r['first']-r['sent'] for r in ok]; e2=[r['end']-r['sent'] for r in ok]
    duration=end-start; window=plan[-1]['offset']+1/plan[-1]['rate']
    toks=sum(r['usage'].get('completion_tokens',0) for r in ok)
    result=dict(stage=a.stage,image=a.image,rate=a.rate,n=a.n,sent=len(sent),ok=len(ok),missed=len(rows)-len(sent),delayed50=sum(r['sent']-r['scheduled']>.05 for r in sent),timeout=sum(r['status']=='timeout' for r in rows),errors=len(sent)-len(ok),start=start,end=end,offer_window=window,offered_rps=len(plan)/window,sent_rps=len(sent)/window,completed_rps=len(ok)/duration,tokens_per_s=toks/duration,tt50=quant(tt,50),tt95=quant(tt,95),e2e50=quant(e2,50),e2e95=quant(e2,95))
    result['passed']=len(ok)==a.n and result['tt95']<=1 and result['delayed50']==0
    save(folder/'summary.json',result)
    print(json.dumps(result),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('image'); p.add_argument('stage'); p.add_argument('rate',type=float); p.add_argument('n',type=int)
    p.add_argument('--mode',default='short'); p.add_argument('--low',type=float); p.add_argument('--leading',type=int,default=0); p.add_argument('--heavy',type=int,default=0); p.add_argument('--capture',action='store_true')
    asyncio.run(run(p.parse_args()))
