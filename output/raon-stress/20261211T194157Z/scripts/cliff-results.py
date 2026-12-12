"""Check trial pairing, cache isolation and all-arrival p95 at the 2,432-token boundary."""
import json, statistics, sys
from pathlib import Path
import numpy as np

r=Path(__file__).resolve().parents[1]
def read(f):return json.loads(f.read_text())
out={};arms=sys.argv[1:] or ['plaincheck','edgebase','optcheck','optbare']
ref={}
for arm in arms:
    timing={}
    for offset in (-4,4):
        name=f'edge-8-2432-{offset:+d}'
        values=[];all_req=[];hits=[];finished=0
        for rep in range(5):
            tag=f'{name}-{rep}'; folder=r/'results'/arm/tag
            s=read(folder/'summary.json'); plan=read(folder/'plan.json')
            if tag in ref:assert ref[tag]==plan,(tag,arm)
            ref[tag]=plan
            prev=read(r/'results'/arm/f'edge-8-2432-{-offset:+d}-{rep}'/'plan.json')
            assert [(p['sha256'],p['target']) for p in plan[:7]]==[(p['sha256'],p['target']) for p in prev[:7]]
            assert plan[-1]['target']==2432+offset
            assert s['completed']==8 and not s['timeouts'] and not s['errors']
            hits.append(s['prefix_hits']);finished+=s['completed'];values.append(s['p95'])
            all_req.extend(q['first']-s['start'] for q in read(folder/'requests.json'))
        timing[str(offset)]=dict(burst_p95_s=values,median=statistics.median(values),pooled_p95=float(np.percentile(all_req,95)),completed=finished,
                                 pass_of_5=sum(v<=1 for v in values),prefix_hits=hits)
    out[arm]=dict(sides=timing,paired_ms=[round((b-a)*1000,2) for a,b in zip(timing['-4']['burst_p95_s'],timing['4']['burst_p95_s'])])
(r/'cliff-results.json').write_text(json.dumps(out,indent=2))
for arm,s in out.items():print(arm, s['paired_ms'],[(k,round(v['pooled_p95'],3),v['pass_of_5'],v['prefix_hits']) for k,v in s['sides'].items()])
