"""Read a completed cell, compare the two telemetry sources and retain censoring."""
import csv, gzip, html, json, math, sqlite3
from pathlib import Path
from collections import Counter
import numpy as np
R=Path(__file__).resolve().parents[1]
def mvals(body):
    vals={}
    for line in body.splitlines():
        if not line.startswith('vllm:'):continue
        name=line.split('{',1)[0].split(' ',1)[0]
        if name.endswith(('_bucket','_created')):continue
        try: v=float(line.rsplit(' ',1)[-1])
        except ValueError:continue
        if math.isfinite(v):vals[name]=vals.get(name,0)+v
    return vals
def rows_for(path,db):
    s=json.loads(path.read_text());folder=path.parent
    rows=json.loads((folder/'requests.json').read_text())
    # Lower bound on launch-to-visible p95 using the observation time of censored streams.
    t=[(r['first'] if r['first'] else r['end'])-s['start'] for r in rows]
    s['all_arrivals_ttft_p95_lower_s']=float(np.percentile(t,95));s['missing_first']=sum(r['first'] is None for r in rows)
    obs=[]
    with gzip.open(folder/'metrics.jsonl.gz','rt') as f:
        for line in f:
            ts,code,body=json.loads(line)
            if code==200:obs.append(mvals(body))
    for k in ['request_queue_time_seconds','time_to_first_token_seconds','request_prefill_time_seconds','request_decode_time_seconds','e2e_request_latency_seconds']:
        def diff(suffix):
            v=[m['vllm:'+k+suffix] for m in obs if 'vllm:'+k+suffix in m]
            return v[-1]-v[0] if len(v)>1 else None
        total,n=diff('_sum'),diff('_count');s['vllm_mean_'+k]=total/n if total is not None and n else None
    s['completed_rps']=s['completed']/(s['end']-s['start'])
    s['client_generated_tps']=s['output_tokens']/(s['end']-s['start'])
    if db is not None:
        kinds=Counter();wait=Counter();gpu=[];width=[];kv=[];queued=[]
        t0=s['start']*1000;t1=s['end']*1000+500
        for kind,payload in db.execute("select kind,payload from event where ts between ? and ? and kind in ('gpu','batch','wait','preempt','gpu_drop')",(t0,t1)):
            kinds[kind]+=1;p=json.loads(payload)
            if kind=='gpu':gpu.append(p['ms'])
            if kind=='wait':wait[p['reason']]+=1
            if kind=='batch':width.append(p['width']);kv.append(p['kv']);queued.append(p['waiting'])
        s.update(profiler_batches=len(width),profiler_max_width=max(width,default=None),profiler_max_waiting=max(queued,default=None),profiler_max_kv=max(kv,default=None),
                 profiler_gpu_p50_ms=float(np.median(gpu)) if gpu else None,profiler_gpu_p95_ms=float(np.percentile(gpu,95)) if gpu else None,
                 profiler_slot_deferrals=wait['slots'],profiler_cache_deferrals=wait['cache'],profiler_preemptions=kinds['preempt'])
        # Use the exact request IDs, including requests still being cancelled after
        # the HTTP deadline. Compare monotonic clocks within a single process.
        per={r['id']:{} for r in rows}
        sql="select req,kind,mono,process,payload from event where req in ("+','.join('?' for _ in per)+") and kind in ('ingress','content','enqueue','member','finish','render','cache_lookup') order by id"
        for rid,k,mono,proc,p in db.execute(sql,tuple(per)):
            per[rid].setdefault(k,(mono,proc,json.loads(p)))
        def elapsed(left,right):
            return [(d[right][0]-d[left][0])/1e9 for d in per.values() if left in d and right in d and d[right][1]==d[left][1]]
        server_tt=elapsed('ingress','content');queue=elapsed('enqueue','member')
        inputs=[d['enqueue'][2]['input'] for d in per.values() if 'enqueue' in d]
        hist=[d['cache_lookup'][2] for d in per.values() if 'cache_lookup' in d]
        s.update(profiler_ingress_count=sum('ingress' in d for d in per.values()),profiler_enqueued=len(inputs),
                 profiler_prompt_min=min(inputs,default=None),profiler_prompt_max=max(inputs,default=None),
                 profiler_first_content_count=len(server_tt),profiler_ttft_p95_s=float(np.percentile(server_tt,95)) if server_tt else None,
                 profiler_ttft_mean_s=float(np.mean(server_tt)) if server_tt else None,
                 profiler_queue_mean_s=float(np.mean(queue)) if queue else None,
                 profiler_queue_p95_s=float(np.percentile(queue,95)) if queue else None,
                 profiler_prefix_hits=sum(v['hits'] for v in hist),profiler_prefix_eligible=sum(v['eligible'] for v in hist),
                 profiler_finished_output_tokens=sum(d['finish'][2]['output'] for d in per.values() if 'finish' in d))
    return s
def main():
    summaries=[]
    for img in sorted((R/'results').iterdir()):
        dbpath=R/'traces'/img.name/'profiling.sqlite'
        db=sqlite3.connect('file:'+str(dbpath)+'?mode=ro&immutable=1',uri=True) if dbpath.exists() else None
        for f in sorted(img.glob('*/summary.json')):summaries.append(rows_for(f,db))
        if db:db.close()
    final=[z for z in summaries if z['image'] not in ('baseline','profiler')]
    with (R/'cells.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for s in final for k in s)));w.writeheader();w.writerows(final)
    lookup={(x['image'],x['context'],x['users']):x for x in summaries if x['tag'].startswith('grid-')}
    out=['<!doctype html><meta charset=utf-8><title>Earlier Raon eager-execution pilot</title><style>body{font:16px system-ui;color:#22303e;margin:4vw;max-width:1200px}table{border-collapse:collapse}td,th{padding:8px 12px;text-align:right;border:1px solid #ccc}td.pass{background:#d5f0db}td.fail{background:#fbd9bc}td.partial{background:#efd6e4}small{display:block}</style><h1>Earlier eager-execution pilot</h1><p>The randomized standard-versus-profiler experiment is documented in RESULTS.md and randomized-pairs.csv.</p><p>Each cell shows p95 seconds from burst release to first visible content and completed requests / arrivals. Green cells completed every request and met the one-second target. Pink cells include censored or failed streams. The ≥ sign marks a lower bound when some first-content timestamps were censored.</p>']
    for img in ('baseline','profiler'):
        xs=sorted({n for i,n,u in lookup if i==img});us=sorted({u for i,n,u in lookup if i==img})
        out+=['<h2>'+img.capitalize()+'</h2><table><tr><th>Input tokens / users</th>'+''.join(f'<th>{u}</th>' for u in us)+'</tr>']
        for n in xs:
            out.append(f'<tr><th>{n:,}</th>')
            for u in us:
                s=lookup.get((img,n,u))
                if not s:out.append('<td>—</td>');continue
                cl='partial' if s['completed']<u else 'pass' if s['pass'] else 'fail'
                out.append(f'<td class="{cl}">{"≥" if s["missing_first"] else ""}{s["all_arrivals_ttft_p95_lower_s"]:.2f}<small>{s["completed"]}/{u}</small></td>')
            out.append('</tr>')
        out.append('</table>')
    (R/'matrix.html').write_text(''.join(out))
if __name__=='__main__':main()
