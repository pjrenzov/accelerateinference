"""Verify prior and fresh request digests, then compare burst and pooled effects."""
import json, math, statistics, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
old=root.parents[1]/'raon-stress/20261211T194157Z'
def read(p):return json.loads(p.read_text())
def pct(xs,q):
    s=sorted(xs);v=(len(s)-1)*q
    return s[math.floor(v)]+(s[math.ceil(v)]-s[math.floor(v)])*(v%1)
def stage(path):
    s=read(path/'summary.json')
    return [x['first']-s['start'] for x in read(path/'requests.json')],s['p95'],read(path/'plan.json')
arms=sys.argv[1:]
out={}
for arm in arms:
    aroot=old if arm in ('plaincheck','optbare') else root
    k=5 if aroot==old else 10
    trial=[]
    for i in range(k):
        tag=f'edge-8-2432-+4-{i}'
        tt,p,plan=stage(aroot/'results'/arm/tag)
        assert plan==stage(root/'results/reference'/tag)[2]
        if i<5: assert plan==stage(old/'results/plaincheck'/tag)[2]
        trial.append(dict(tt=tt,p95=p))
    out[arm]=dict(pooled_first5_s=pct([x for t in trial[:5] for x in t['tt']],.95),
                  pooled_full_s=pct([x for t in trial for x in t['tt']],.95),
                  burst_min_s=min(t['p95'] for t in trial),burst_max_s=max(t['p95'] for t in trial))
    if arm not in ('plaincheck','optbare','stockplain') and (root/'results/stockplain').exists():
        gains=[stage(root/'results/stockplain'/f'edge-8-2432-+4-{i}')[1]-t['p95'] for i,t in enumerate(trial)]
        out[arm].update(paired_p95_gain_mean_s=statistics.mean(gains),paired_min_s=min(gains),paired_max_s=max(gains))
(root/'paired-results.json').write_text(json.dumps(out,indent=2))
print(out)
