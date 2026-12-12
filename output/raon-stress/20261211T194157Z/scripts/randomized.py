"""Precommit mixed-length random trials. Each image receives identical synthetic text."""
import argparse,asyncio,hashlib,json,math,random,statistics,time
from pathlib import Path
import aiohttp,numpy as np
import workload as w
R=w.ROOT
def read(p):return json.loads(p.read_text())
def manifest():
    rng=random.Random(127719)
    trials=[]
    for block in range(25):
        # Some draws cover the entire range uniformly; others cover log-scale
        # regions so users of one A100 see both sides of an interactive threshold.
        modes=['uniform','log','log','log','small','small','small','medium','medium','medium']
        rng.shuffle(modes)
        for mode in modes:
            if mode=='uniform':
                users=rng.randint(1,256);lo,hi=256,100000
            elif mode=='log':
                users=min(256,round(2**rng.uniform(0,8)));center=2**rng.uniform(8,math.log2(100000))
                lo,hi=max(256,round(center/2)),min(100000,round(center*2))
            elif mode=='small':
                users=rng.randint(1,5);lo,hi=256,rng.randint(1400,14000)
            else:
                users=rng.randint(2,20);lo,hi=256,rng.randint(1500,8500)
            lens=[rng.randint(lo,hi) for _ in range(users)]
            n=len(trials);trials.append(dict(trial=n,users=users,lengths=lens,sampling=mode,shared=rng.random()<.25,tag=f'random-{n:03d}'))
    f=R/'random-manifest.json'
    if f.exists():assert trials==read(f)
    else:w.dump(f,trials)
    return trials
async def run(a):
    trials=manifest();cal=read(R/'tokenizer-calibration.json');w.WORDS=cal['words']
    key=next(l.split('=',1)[1].strip().strip('"').strip("'") for l in Path('/home/admin2/raon-vllm/server.env').read_text().splitlines() if l.startswith('VLLM_API_KEY='))
    async with aiohttp.ClientSession(headers={'Authorization':'Bearer '+key},connector=aiohttp.TCPConnector(limit=280),read_bufsize=131072) as s:
        c=w.Client(s,a.image,cal)
        async def replay(t,tag,*,trace=False,index=0,limit=8,lens=None):
            lens=lens or t['lengths'];common='common-'+tag if t['shared'] else None
            if common:await c.stage('prime-'+tag,max(lens),1,shared=common,mode='prime',limit=2,timeout=240)
            return await c.stage(tag,max(lens),len(lens),lengths=lens,shared=common,mode='shared' if common else 'private',trace=trace,trace_index=index,limit=limit,timeout=90 if len(lens)==1 else 60)
        if a.action=='screen':
            for n in [256,4096,100000]:await c.stage(f'warm-standard-{n}',n,1,timeout=600)
            for t in trials[a.begin:a.end]:await replay(t,t['tag'])
        elif a.action=='warm':
            for n in [256,4096,100000]:await c.stage(f'warm-standard-{n}',n,1,timeout=600)
        else:
            cfg=read(R/'random-incident.json');t=trials[cfg['trial']]
            if a.action=='confirm':
                await replay(t,'incident-warm')
                for k in range(a.repeats):await replay(t,f'confirm-{k:02}')
                for k in range(4):await replay(t,f'quality-{k:02}',limit=32)
            if a.action=='trace':
                await replay(t,'kernel-capture',trace=True,index=cfg['trace_index'])
                import incident
                incident.summarize_kernels(a.image)
                if a.image in ('optcheck', 'edgebase'):
                    import edges
                    await edges.capture_cliff(c,t)
            if a.action=='neighbors':
                for factor in [.85,.92,1.0,1.08]:
                    lens=[max(256,min(100000,round(n*factor))) for n in t['lengths']]
                    for k in range(4):await replay(t,f'near-{factor}-{k}',lens=lens)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['manifest','screen','warm','confirm','trace','neighbors']);p.add_argument('image',nargs='?');p.add_argument('--begin',type=int,default=0);p.add_argument('--end',type=int,default=50);p.add_argument('--repeats',type=int,default=20)
    a=p.parse_args()
    if a.action=='manifest':manifest()
    else:asyncio.run(run(a))
