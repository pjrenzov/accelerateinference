"""Resolve the critical late arrival and shared GPU steps in one clean replay."""
from collections import Counter
import json, sqlite3, sys
from pathlib import Path
import numpy as np

r=Path(__file__).resolve().parents[1]
arm=sys.argv[1]
dbfile=r/'traces'/arm/'profiling.sqlite'
if not dbfile.exists():dbfile=r/'data'/arm/'db/profiling.sqlite'
db=sqlite3.connect(f'file:{dbfile}?mode=ro',uri=True)
cases={}
for stage in sorted((r/'results'/arm).glob('*')):
    if not (stage/'summary.json').exists():continue
    tag=stage.name
    if not tag.startswith(('confirm-','near-','capacity-','random-','kernel-capture')):continue
    summary=json.loads((stage/'summary.json').read_text())
    rows=json.loads((stage/'requests.json').read_text())
    visible=[q for q in rows if q['first']]
    if not visible:continue
    who=min(visible,key=lambda q:abs(q['first']-summary['start']- (summary['p95'] or 0)))
    start=summary['start'];end=who['first']
    ids={q['id'] for q in rows}
    bystep={}
    # Batches dispatched before this client's first visible content, including the
    # queue ahead of the request, and their asynchronous worker CUDA events.
    for step,ts,meta in db.execute("select step,ts,payload from event where kind='batch' and ts between ? and ? order by ts,id",(start*1000,end*1000)):
        mem={i:json.loads(p) for i,p in db.execute("select req,payload from event where kind='member' and step=?",(step,))}
        if not mem.keys() & ids:continue
        gpu=db.execute("select payload from event where kind='gpu' and step=?",(step,)).fetchone()
        bystep[step]=dict(off_ms=round(ts-start*1000,2),**json.loads(meta),
                          prefill=sum(x['prefill'] for x in mem.values()),probe=mem.get(who['id']),gpu_ms=json.loads(gpu[0])['ms'] if gpu else None)
    evs=[(kind,ts-start*1000,json.loads(p)) for kind,ts,p in db.execute("select kind,ts,payload from event where req=? and kind in ('ingress','render','enqueue','cache_lookup','wait','content','finish') order by id",(who['id'],))]
    cases[tag]=dict(ttft_ms=round((end-start)*1000,2),probe_index=who['index'],probe_events=evs,steps=list(bystep.values()),peak_waiting=max((d['waiting'] for d in bystep.values()),default=0))
(r/f'{arm}-timeline.json').write_text(json.dumps(cases,indent=2))
for g in ('0.85','0.92','1.0','1.08'):
    subset=[v for k,v in cases.items() if k.startswith('near-'+g+'-')]
    if subset:print(g,'p95 probe ms',round(np.median([s['ttft_ms'] for s in subset])), 'number of prefill steps',[sum(v['prefill']>0 for v in c['steps']) for c in subset])
