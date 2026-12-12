"""Compare matching diagnostic forwards and union GPU intervals across streams."""
import json, sqlite3, sys, zlib
from collections import Counter
from pathlib import Path

root=Path(__file__).resolve().parents[1]
out={}
for arm in sys.argv[1:]:
    family=json.loads((root/f'{arm}-cliff-trace-+4-paired-families.json').read_text())
    step=next(s for s in family if s['prefill_tokens']==4 and s['batch']['tokens']==11)
    with sqlite3.connect(f'file:{root}/traces/{arm}/profiling.sqlite?mode=ro',uri=True) as db:
        blob=db.execute("SELECT c.compressed FROM event e JOIN capture_raw c ON c.event_id=e.id WHERE e.step=?",(step['step'],)).fetchone()[0]
    events=json.loads(zlib.decompress(blob))
    intervals=sorted((float(e['ts']),float(e['ts'])+e['us']) for e in events if e.get('device',0)==0)
    merged=[]
    for start,end in intervals:
        if merged and start<=merged[-1][1]:
            merged[-1][1]=max(merged[-1][1],end)
        else:merged.append([start,end])
    span=merged[-1][1]-merged[0][0]
    busy=sum(b-a for a,b in merged)
    kinds=Counter(x['kind'] for x in events)
    rda=[x for x in events if x['kind']=='kernel' and 'fused_recurrent_rda_fwd_kernel' in x['name']]
    out[arm]=dict(step=step['step'],tokens=11,prefill_tokens=4,activity_counts=kinds,
                  traced_span_ms=span/1000,union_activity_ms=busy/1000,
                  traced_uncovered_ms=(span-busy)/1000,named_kernel_sum_ms=step['sum_us']/1000,
                  marlin_dense_ms=step['families'].get('Marlin dense',0)/1000,
                  marlin_moe_ms=step['families'].get('Marlin MoE',0)/1000,
                  short_scan_kernels=len(rda),short_scan_total_ms=sum(x['us'] for x in rda)/1000)
(root/'trace-tail.json').write_text(json.dumps(out,indent=2))
for arm,summary in out.items():print(arm,summary)
