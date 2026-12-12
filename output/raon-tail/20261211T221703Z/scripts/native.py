"""Pool vLLM counter deltas and compare with the identical client-visible stages."""
import gzip, json, re, sys
from collections import Counter
from pathlib import Path

root=Path(__file__).resolve().parents[1]
def counters(raw):
    c=Counter()
    for line in raw.splitlines():
        if line.startswith('vllm:'):
            key, value=line.rsplit(' ',1)
            name=key.partition('{')[0][5:]
            if name.endswith('_bucket'):
                upper=re.search(r'\ble="([^"]+)"',key)
                if upper: c[name+':'+upper[1]]+=float(value)
            else: c[name]+=float(value)
    return c

def metrics(arm, tags):
    totals=Counter()
    for path in tags:
        with gzip.open(path/'metrics.jsonl.gz','rt') as stream:
            frames=[json.loads(line) for line in stream]
        bodies=[frame[2] for frame in frames if frame[1]==200]
        before,after=counters(bodies[0]),counters(bodies[-1])
        for key in after:totals[key]+=after[key]-before[key]
    name='time_to_first_token_seconds'
    n=totals[name+'_count']
    assert n==len(tags)*(10 if tags[0].name.startswith('confirm-') else 8),(arm,n)
    intervals=sorted((float(k.split(':')[1]),v) for k,v in totals.items() if k.startswith(name+'_bucket:'))
    p95=next((b for b,c in intervals if c>=n*.95),None)
    return dict(count=int(n),mean_server_ttft_s=totals[name+'_sum']/n,
                native_ttft_p95_bucket_le=p95,server_within_1s=totals[name+'_bucket:1.0'],
                mean_queue_s=totals['request_queue_time_seconds_sum']/n,
                mean_prefill_s=totals['request_prefill_time_seconds_sum']/n,
                mean_e2e_s=totals['e2e_request_latency_seconds_sum']/n,
                prefix_hits=totals['prefix_cache_hits_total'],preemptions=totals['num_preemptions_total'])
out={}
for arm in sys.argv[1:]:
    base=root/'results'/arm
    out[arm]={name:metrics(arm,sorted(base.glob(pattern))) for name,pattern in
              [('below','edge-8-2432--4-*'),('above','edge-8-2432-+4-*'),('ten','confirm-*')]}
(root/'native-metrics.json').write_text(json.dumps(out,indent=2))
for arm in out:print(arm,out[arm]['above'])
