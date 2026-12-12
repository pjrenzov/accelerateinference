"""Recover additive GPU activity by family from complete Kineto data."""
from collections import Counter
from pathlib import Path
import json, sqlite3, sys, zlib

r = Path(__file__).resolve().parents[1]
arm = sys.argv[1]
dbpath = r/'traces'/arm/'profiling.sqlite'
if not dbpath.exists():
    dbpath = r/'data'/arm/'db/profiling.sqlite'
db = sqlite3.connect(f'file:{dbpath}?mode=ro',uri=True)
tag = sys.argv[2] if len(sys.argv)>2 else 'kernel-capture'
folder = r/'results'/arm/tag
stage = json.loads((folder/'summary.json').read_text())
probe = next(p['id'] for p in json.loads((folder/'plan.json').read_text()) if p['id'].startswith('rpfeed'))
out=[]
for step, payload, blob in db.execute("select e.step,e.payload,c.compressed from event e join capture_raw c on c.event_id=e.id where e.ts between ? and ? order by e.id",(stage['start']*1000,stage['end']*1000+5000)):
    if not db.execute("select 1 from event where kind='member' and step=? and req=?",(step,probe)).fetchone():
        continue
    if not step.startswith('diagnostic-'):
        continue
    b = json.loads(db.execute("select payload from event where kind='batch' and step=?",(step,)).fetchone()[0])
    members=[json.loads(x[0]) for x in db.execute("select payload from event where kind='member' and step=?",(step,))]
    families,names=Counter(),Counter()
    for k in json.loads(zlib.decompress(blob)):
        if k['kind']!='kernel':continue
        name=k['name']; low=name.lower()
        if 'marlin_moe' in low: family='Marlin MoE'
        elif 'marlin' in low: family='Marlin dense'
        elif 'ampere_bf16' in low or 'gemm' in low or 'cublas' in low: family='Other GEMM'
        elif 'mhc' in low: family='mHC'
        elif 'flash' in low or 'attention' in low or 'fmha' in low: family='Attention'
        elif 'gated_delta' in low or 'chunk_' in low or 'rda' in low: family='Recurrent attention'
        else: family='Other kernels'
        families[family]+=k['us']; names[name]+=k['us']
    out.append(dict(step=step,batch=b,prefill_tokens=sum(m['prefill'] for m in members),sum_us=sum(families.values()),families=families,top=names.most_common(12)))
assert out and any(x['sum_us'] for x in out)
suffix = 'families' if tag=='kernel-capture' else tag+'-families'
(r/f'{arm}-{suffix}.json').write_text(json.dumps(out,indent=2))
for x in out: print(x['batch']['tokens'],x['prefill_tokens'],round(x['sum_us']/1000,1),{k:round(v/1000,1) for k,v in x['families'].most_common(4)})
