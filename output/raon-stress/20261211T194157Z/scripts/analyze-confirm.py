"""Pair completed requests by prompt digest across serving arms and count censoring."""
from collections import Counter
import json, math, statistics, sys
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1]
names = sys.argv[1:] or ['plaincheck', 'randomprof', 'optcheck']
def read(p): return json.loads(p.read_text())

def request_map(arm, pattern):
    result = {}
    for summary in sorted((root/'results'/arm).glob(pattern+'/summary.json')):
        folder = summary.parent
        s = read(summary)
        plan = read(folder/'plan.json')
        rows = read(folder/'requests.json')
        assert len(rows) == len(plan) == s['users']
        for p, r in zip(plan, rows):
            assert p['id'] == r['id'] and p['index'] == r['index']
            result[(s['tag'],r['index'])] = dict(
                prompt=p['sha256'], target=p['target'], output_limit=p['max_tokens'],
                completed=r['status']=='ok', start=s['start'], row=r)
    return result

def time_stats(items):
    values=list(items)
    elapsed=[(v['row']['first'] or v['row']['end'])-v['start'] for v in values]
    return dict(n=len(values), complete=sum(v['completed'] for v in values),
                visible=sum(v['row']['first'] is not None for v in values),
                p50=float(np.percentile(elapsed,50)),p95=float(np.percentile(elapsed,95)),
                within_one_second=sum(v['row']['first'] is not None and dt<=1 for v,dt in zip(values,elapsed)))

def validate(a,b):
    assert a.keys() == b.keys() and a, "unmatched requests"
    assert all((r['prompt'],r['target'],r['output_limit']) ==
               (b[key]['prompt'],b[key]['target'],b[key]['output_limit']) for key,r in a.items())

out={'arms':{},'pairs':{},'quality':{}}
held={}
for name in names:
    m=held[name]=request_map(name,'confirm-*')
    assert len(m)>0
    reps=sorted(set(k[0] for k in m))
    assert len(reps)==20
    counts=Counter()
    for key, v in m.items(): counts[v['row']['status']]+=1
    blocks=[time_stats(v for k,v in m.items() if k[0] in grp) for grp in (reps[:10],reps[10:])]
    bursts={r:time_stats(v for k,v in m.items() if k[0]==r) for r in reps}
    out['arms'][name]=dict(pooled=time_stats(m.values()),blocks=blocks,bursts=bursts,
                           passing_bursts=sum(s['complete']==s['n'] and s['p95']<=1 for s in bursts.values()),statuses=counts)
ref=names[0]
for name in names[1:]:
    a,b=held[ref],held[name];validate(a,b)
    tags=sorted(set(k[0] for k in a))
    # Resample entire matched bursts to preserve correlation between concurrent requests.
    pa=np.array([[(a[k]['row']['first'] or a[k]['row']['end'])-a[k]['start'] for k in a if k[0]==tag] for tag in tags])
    pb=np.array([[(b[k]['row']['first'] or b[k]['row']['end'])-b[k]['start'] for k in a if k[0]==tag] for tag in tags])
    idx=np.random.default_rng(127719).integers(0,len(tags),size=(2000,len(tags)))
    pct_a=np.percentile(pa[idx],95,axis=(1,2));pct_b=np.percentile(pb[idx],95,axis=(1,2))
    out['pairs'][name]=dict(ref=ref,n=len(a),p95_change_s=float(np.percentile(pb,95)-np.percentile(pa,95)),paired_burst_bootstrap_95_ci=np.percentile(pct_b-pct_a,[2.5,97.5]).tolist())
    qa,qb=request_map(ref,'quality-*'),request_map(name,'quality-*');validate(qa,qb)
    exact=0;first=0;positions=0;matched=0;delta=[];same_prefix_delta=[];variants=[]
    for k,v in qa.items():
        ra,rb=v['row'],qb[k]['row']
        assert ra['status']=='ok' and rb['status']=='ok'
        eq=ra['text']==rb['text'];exact+=eq
        la,lb=ra.get('logprobs',[]),rb.get('logprobs',[])
        assert la and lb and len(la)==len(lb)==32
        first+=la[0]['token']==lb[0]['token'];prefix_equal=True
        for x,y in zip(la,lb):
            same=x['token']==y['token'];positions+=1;matched+=same
            if same and prefix_equal:
                diff=abs(x['logprob']-y['logprob'])
                if math.isfinite(diff):same_prefix_delta.append(diff)
            prefix_equal=prefix_equal and same
        if not eq and len(variants)<5: variants.append([k,ra['text'],rb['text']])
    out['quality'][name]=dict(n=len(qa),exact=exact,first_tokens=first,positions=positions,matching_positions=matched,
                               matched_prefix_logprob_max=max(same_prefix_delta,default=None),examples=variants)
(root/'matched-confirm.json').write_text(json.dumps(out,indent=2))
for name,x in out['arms'].items():print(name,x['pooled'],x['passing_bursts'],x['blocks'])
for k,x in out['quality'].items():print(k,{a:b for a,b in x.items() if a!='examples'})
