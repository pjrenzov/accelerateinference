"""Refine a single-user context knee, replay held-out prompts, and record kernel evidence."""
import argparse, asyncio, json, sqlite3, statistics, zlib
from collections import Counter
from pathlib import Path
import aiohttp,numpy as np
import workload as w
R=w.ROOT
async def run(image,choose):
    cal=json.loads((R/'tokenizer-calibration.json').read_text());w.WORDS=cal['words']
    key=next(l.split('=',1)[1].strip().strip('"').strip("'") for l in Path('/home/admin2/raon-vllm/server.env').read_text().splitlines() if l.startswith('VLLM_API_KEY='))
    async with aiohttp.ClientSession(headers={'Authorization':'Bearer '+key},connector=aiohttp.TCPConnector(limit=280)) as s:
        c=w.Client(s,image,cal);target=R/'incident.json'
        if choose and not target.exists():
            obs=[]
            for n in w.LENGTHS:
                b=json.loads((R/'results/baseline'/f'grid-{n}-1'/'summary.json').read_text())
                p=json.loads((R/'results'/image/f'grid-{n}-1'/'summary.json').read_text())
                if p['p95'] and b['p95']:obs.append((n,b['p95'],p['p95']))
            # The first burst at a new shape can compile kernels. Recheck the
            # adjacent warm single-user points before calling a change a cliff.
            trials=[];lo=None;hi=None
            for n,_,_ in obs:
                ss=[await c.stage(f'warm-frontier-{n}-{k}',n,1,timeout=240) for k in range(3)]
                values=[x['p95'] for x in ss if x['completed']==1]
                if len(values)!=3:continue
                trials.append([n,statistics.median(values)])
                if max(values)<1:lo=n
                if lo and min(values)>1:
                    hi=n;break
            if not lo or not hi:raise RuntimeError(f'No repeatable warm crossing: {trials}')
            chosen=hi
            for it in range(7):
                n=((lo+hi)//128)*64
                if n<=lo or n>=hi:break
                ss=[await c.stage(f'locate-{it}-{k}',n,1) for k in range(3)]
                v=statistics.median(x['p95'] for x in ss)
                trials.append([n,v])
                if v>1:chosen=hi=n
                else:lo=n
                if 1.035<=v<=1.10 and min(x['p95'] for x in ss)>1:break
            # Inspect nearby scheduler-chunk and recurrent page boundaries for
            # a reproducible local discontinuity. Preserve the smooth crossing
            # if the data cannot support a separate kernel-cliff claim.
            jumps=[]
            for quantum in (4096,2432):
                edge=round(chosen/quantum)*quantum
                if edge<256:continue
                pair=[]
                for v in [edge-8,edge+8]:
                    tests=[await c.stage(f'edge-{quantum}-{v}-{k}',v,1) for k in range(4)]
                    pair.append(statistics.median(z['p95'] for z in tests[1:]))
                jumps.append(dict(left=edge-8,right=edge+8,seconds=pair,ratio=pair[1]/pair[0]))
            cliff=[x for x in jumps if x['seconds'][0]<=1 and x['seconds'][1]>1 and x['ratio']>=1.08]
            if cliff:chosen=max(cliff,key=lambda x:x['ratio'])['right']
            w.dump(target,dict(context=chosen,users=1,output=8,grid=obs,calibration=trials,nearby_boundaries=jumps))
        config=json.loads(target.read_text());n=config['context']
        await c.stage('incident-warm',n,1,timeout=300)
        for k in range(40):await c.stage(f'incident-{k:02}',n,1,timeout=90)
        for k in range(8):await c.stage(f'quality-{k:02}',n,1,limit=32,timeout=120)
        if image!='plain-confirm':await c.stage('kernel-capture',n,1,limit=2,trace=True)
    if image!='plain-confirm': summarize_kernels(image)
    summarize_latency(image,n)

def summarize_kernels(image):
    with sqlite3.connect('file:'+str(R/'data'/image/'db/profiling.sqlite')+'?mode=ro',uri=True) as db:
        rec=[];cap=json.loads((R/'results'/image/'kernel-capture'/'summary.json').read_text())
        for eid,step,payload,blob in db.execute("select e.id,e.step,e.payload,c.compressed from event e join capture_raw c on c.event_id=e.id where e.ts between ? and ? order by e.id",(cap['start']*1000,cap['end']*1000+5000)):
            raw=json.loads(zlib.decompress(blob)); kernels=[r for r in raw if r['kind']=='kernel'];names=Counter()
            for r in kernels:names[r['name']]+=r['us']
            b=db.execute("select payload from event where kind='batch' and step=?",(step,)).fetchone()
            rec.append(dict(id=eid,step=step,batch=json.loads(b[0]) if b else None,kernels=len(kernels),sum_us=sum(names.values()),top=names.most_common(15)))
        assert rec and sum(x['kernels'] for x in rec)>0
        w.dump(R/f'{image}-kernels.json',rec)

def summarize_latency(image,n):
    groups=[]
    for group in range(2):
        v=[json.loads((R/'results'/image/f'incident-{k:02}'/'requests.json').read_text())[0] for k in range(group*20,group*20+20)]
        groups.append(dict(n=len(v),ok=sum(r['status']=='ok' for r in v),p95=float(np.percentile([r['first']-r['sent'] for r in v if r['first']],95)),median=statistics.median(r['first']-r['sent'] for r in v if r['first'])))
    w.dump(R/f'{image}-incident.json',groups);print(image,n,groups,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('image');p.add_argument('--choose',action='store_true');a=p.parse_args();asyncio.run(run(a.image,a.choose))
