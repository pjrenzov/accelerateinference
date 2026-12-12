"""Bracket with two independent, matched stages per boundary rate."""
import json, subprocess, sys
from pathlib import Path
R=Path(__file__).resolve().parent.parent
image=sys.argv[1]
def label(rate): return f'{rate:g}'.replace('.','p')
def run(stage,rate,n,*args):
    folder=R/'results'/image/stage
    if not (folder/'summary.json').exists():
        subprocess.run([sys.executable,str(R/'scripts/bench.py'),image,stage,str(rate),str(n),*map(str,args)],check=True)
    return json.loads((folder/'summary.json').read_text())
def shorts(rate,rep):
    return run(f'short-{label(rate)}-r{rep}',rate,48)['passed']
def shared():
    run('cold-unloaded',1,1); run('warmup',2,6); run('unloaded',1,1)
def bracket():
    # Two consecutive labels per tested rate. Mixed outcomes remain indeterminate.
    pvs={}; fvs={}; mixed=[]
    def test(rate):
        r=[shorts(rate,i) for i in [1,2]]
        if all(r): pvs[rate]=r; return True
        if not any(r): fvs[rate]=r; return False
        mixed.append(rate); return None
    rate=1
    for _ in range(8):
        v=test(rate)
        if pvs and fvs: break
        rate=rate*2 if (pvs or v is True) and not fvs else rate/2 if (fvs or v is False) else rate/2
        if rate<0.125 or rate>32: break
    if pvs and fvs:
        for _ in range(3):
            lo,hi=max(pvs),min(fvs)
            tried=sorted({lo,hi,*[m for m in mixed if lo<m<hi]})
            gaps=[(b-a,a,b) for a,b in zip(tried,tried[1:])]
            if not gaps: break
            _,a,b=max(gaps); mid=round((a+b)/2,5)
            test(mid)
    outcome={'pass':max(pvs) if pvs else None,'fail':min(fvs) if fvs else None,'mixed':mixed}
    (R/'results'/image/'boundary.json').write_text(json.dumps(outcome))
    return outcome
if __name__=='__main__':
    shared()
    if image=='profile':
        # Replay all baseline stages, in original order, before any extra profiler-specific refinement.
        summaries=[json.loads(f.read_text()) for f in (R/'results/baseline').glob('short-*/summary.json')]
        for s in sorted(summaries,key=lambda x:x['start']): run(s['stage'],s['rate'],s['n'])
    b=bracket()
    baseline=json.loads((R/'results/baseline/boundary.json').read_text())
    lo,hi=baseline['pass'],baseline['fail']
    if not lo or not hi: sys.exit('no two-sided baseline bracket')
    low=lo/2
    # Reuse a failing rate already offered in the ramp to expose the backlog clearly.
    failures=[json.loads(f.read_text()) for f in (R/'results/baseline').glob('short-*/summary.json')]
    high=max(s['rate'] for s in failures if not s['passed'])
    def burst(stage,capture):
        run(stage,high,120,'--leading',12,'--heavy',76,'--low',low,*(['--capture'] if capture else []))
    burst('burst-clean',False)
    burst('burst-trace',image=='profile')
    run('mixed',lo,40,'--mode','mixed'); run('longreply',low,32,'--mode','longreply')
