"""Export a paired overview of the randomized discovery runs, including all timeouts."""
import csv, gzip, json, math, statistics
from pathlib import Path
import numpy as np

r=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text())
manifest={t['tag']:t for t in read(r/'random-manifest.json')}
arms=('standard','randomprof')
summary={}
pairs=[]
for f in sorted((r/'results/standard').glob('random-*/summary.json')):
    tag=f.parent.name;t=manifest[tag];dirs=[r/'results'/arm/tag for arm in arms]
    if not all((d/'summary.json').exists() for d in dirs):continue
    plans=[read(d/'plan.json') for d in dirs]
    assert plans[0]==plans[1] and [p['target'] for p in plans[0]]==t['lengths']
    row=dict(tag=tag,users=t['users'],min_tokens=min(t['lengths']),max_tokens=max(t['lengths']),total_tokens=sum(t['lengths']),shared=t['shared'])
    for arm,d in zip(arms,dirs):
        s=read(d/'summary.json');requests=read(d/'requests.json')
        row[arm+'_p95_completed']=s['p95']
        row[arm+'_p95_lower_bound']=float(np.percentile([(v['first'] or v['end'])-s['start'] for v in requests],95))
        for key in ('completed','timeouts','errors','pass','within_1s','peak_wait','peak_kv','preemptions','prefix_hits','start','end'):
            row[arm+'_'+key]=s[key]
        last_busy=None;drained=None
        with gzip.open(d/'metrics.jsonl.gz','rt') as stream:
            for line in stream:
                ts,status,body=json.loads(line)
                if status!=200 or ts<s['start']:continue
                vals=[float(x.rsplit(' ',1)[-1]) for x in body.splitlines() if x.startswith(('vllm:num_requests_running{','vllm:num_requests_waiting{'))]
                if len(vals)!=2:continue
                if any(vals):last_busy=ts;drained=None
                elif last_busy and ts>=s['end'] and drained is None:drained=ts
        row[arm+'_drain_observed_after_client_s']=drained-s['end'] if drained is not None else None
    pairs.append(row)
assert pairs
with (r/'randomized-pairs.csv').open('w',newline='') as out:
    w=csv.DictWriter(out,fieldnames=list(pairs[0]));w.writeheader();w.writerows(pairs)
for arm in arms:
    a=lambda k:[q[arm+'_'+k] for q in pairs]
    summary[arm]=dict(trials=len(pairs),requests=sum(q['users'] for q in pairs),completed=sum(a('completed')),timeouts=sum(a('timeouts')),errors=sum(a('errors')),passing=sum(a('pass')),peak_queue=max(a('peak_wait')),peak_kv=max(a('peak_kv')),preemptions=sum(a('preemptions')),prefix_hits=sum(a('prefix_hits')))
clean=[q for q in pairs if all(q[arm+'_completed']==q['users'] for arm in arms)]
rel=[(q['randomprof_p95_completed']/q['standard_p95_completed']-1)*100 for q in clean]
summary['matched_complete_bursts']=dict(n=len(clean),median_percent_change=statistics.median(rel),q25_q75=np.percentile(rel,[25,75]).tolist())
summary['domain']=dict(min_users=min(q['users'] for q in pairs),max_users=max(q['users'] for q in pairs),min_tokens=min(q['min_tokens'] for q in pairs),max_tokens=max(q['max_tokens'] for q in pairs))
(r/'screen-summary.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary))
