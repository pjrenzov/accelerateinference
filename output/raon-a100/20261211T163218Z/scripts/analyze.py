"""Produce auditable stage summaries and aligned, stage-relative incident records."""
from pathlib import Path
import collections, csv, gzip, json, math, re, sqlite3, statistics, zlib
import numpy as np
R=Path(__file__).resolve().parent.parent
def j(p): return json.loads(p.read_text())
def jl(p): return [json.loads(v) for v in p.read_text().splitlines()]
def write_csv(path,rows):
    if rows:
        with path.open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in rows for k in row))); w.writeheader(); w.writerows(rows)
def q(vals,p):
    vals=list(vals)
    return round(float(np.percentile(vals,p)),6) if vals else None
def ttf(r): return r['first']-r['sent']
def met(path):
    names=set(); trend=[]
    with gzip.open(path,'rt') as f:
        for line in f:
            ts,status,body=json.loads(line)
            m=collections.defaultdict(float)
            for l in body.splitlines():
                if not l.startswith('vllm:'): continue
                nm=re.split(r'[ {]',l,1)[0]; names.add(nm)
                if nm.endswith(('_created','_bucket')): continue
                try: val=float(l.rsplit(' ',1)[-1])
                except ValueError: continue
                if math.isfinite(val): m[nm]+=val
            trend.append(dict(ts=ts,http=status,**m))
    return names,trend
def metrics_col(trend,key):
    return [v[key] for v in trend if key in v]
def delta(trend,key):
    vs=metrics_col(trend,key)
    return vs[-1]-vs[0] if vs else None
def stage(path):
    s=j(path/'summary.json'); rows=sorted(jl(path/'requests.jsonl'),key=lambda r:r['i'])
    good=[r for r in rows if r['status']=='ok']
    names,tr=met(path/'metrics.jsonl.gz')
    queue='vllm:num_requests_waiting'; run='vllm:num_requests_running'
    def peak(key): return max(metrics_col(tr,key),default=None)
    s.update(peak_wait=peak(queue),peak_running=peak(run),peak_kv=peak('vllm:kv_cache_usage_perc'),preemptions=delta(tr,'vllm:num_preemptions_total'),
        server_prompt_tokens=delta(tr,'vllm:prompt_tokens_total'),server_gen_tokens=delta(tr,'vllm:generation_tokens_total'),
        error_pct=100*s['errors']/s['sent'] if s['sent'] else None,
        prompt_min=min((r['usage'].get('prompt_tokens',math.inf) for r in good),default=None),prompt_max=max((r['usage'].get('prompt_tokens',0) for r in good),default=None),
        output_min=min((r['usage'].get('completion_tokens',math.inf) for r in good),default=None),output_max=max((r['usage'].get('completion_tokens',0) for r in good),default=None))
    with (path/'gpu.csv').open() as f:
        gpu=[row for row in csv.reader(f) if len(row)>=6]
    for col,name in [(2,'gpu_util_pct'),(3,'gpu_mem_mib'),(4,'gpu_temp_c'),(5,'gpu_power_w')]:
        values=[]
        for row in gpu:
            try: values.append(float(row[col]))
            except ValueError: pass
        s[name+'_p50']=q(values,50); s[name+'_max']=max(values,default=None)
    for field in ('request_queue_time_seconds','time_to_first_token_seconds','request_prefill_time_seconds','request_decode_time_seconds'):
        total=delta(tr,'vllm:'+field+'_sum'); n=delta(tr,'vllm:'+field+'_count')
        s[field+'_mean']=total/n if n and total is not None else None
    if s['stage']=='mixed':
        for label,pred in [('short',lambda r:r['expected_prompt']<512),('long',lambda r:r['expected_prompt']>512)]:
            group=[r for r in good if pred(r)]
            s[label+'_n']=len(group); s[label+'_tt95']=q(map(ttf,group),95)
    s['late_ms_p95']=q(((r['sent']-r['scheduled'])*1000 for r in rows if 'sent' in r),95)
    s['prefix_cache_tokens_hit']=delta(tr,'vllm:prefix_cache_hits_total')
    s['prefix_cache_tokens_queried']=delta(tr,'vllm:prefix_cache_queries_total')
    gen=metrics_col(tr,'vllm:generation_tokens_total')
    s['server_gen_tps_scrape_window']=(gen[-1]-gen[0])/(tr[-1]['ts']-tr[0]['ts']) if len(gen)>1 and tr[-1]['ts']>tr[0]['ts'] else None
    s['per_request_output_tps_p50']=q((r['usage']['completion_tokens']/(r['end']-r['sent']) for r in good if 'completion_tokens' in r['usage']),50)
    if s['stage'].startswith('burst'):
        returned=[r for r in rows if r['phase']=='return']
        switch=returned[0]['scheduled']
        # Recovery begins when three consecutive post-return arrivals meet TTFT and
        # two consecutive scrapes report no waiting requests.
        clear=next((v['ts'] for i,v in enumerate(tr[:-1]) if v['ts']>=switch and v.get(queue)==0 and tr[i+1].get(queue)==0),None)
        trio=next((returned[i]['scheduled'] for i in range(len(returned)-2) if all(r['status']=='ok' and ttf(r)<=1 for r in returned[i:i+3])),None)
        s['queue_drain_s']=clear-switch if clear else None
        s['recovery_s']=max(clear,trio)-switch if clear and trio else None
        s['return_final10_tt95']=q((ttf(r) for r in returned[-10:] if r['status']=='ok'),95)
        s['high_tt95']=q((ttf(r) for r in good if r['phase']=='overload'),95)
    return s,names,tr
def trace(dbfile,folder):
    db=sqlite3.connect('file:'+str(dbfile)+'?mode=ro&immutable=1',uri=True)
    ss=j(folder/'summary.json'); bounds=(int(ss['start']*1000),int(ss['end']*1000)+2000)
    sql='select id,ts,kind,step,payload from event where ts between ? and ? and kind in ("batch","gpu","wait","preempt","capture","gpu_drop") order by ts,id'
    batches={}; gpu={}; captures=[]; waits=collections.Counter(); kernels=collections.Counter(); families=collections.Counter(); stats=collections.Counter()
    for eid,ts,kind,step,payload in db.execute(sql,bounds):
        p=json.loads(payload); stats[kind]+=1
        if kind=='batch': batches[step]=dict(ts=ts/1000,step=step,**p)
        if kind=='gpu': gpu[step]=p['ms']
        if kind=='wait': waits[p['reason']]+=1
        if kind=='capture':
            raw=db.execute('select compressed from capture_raw where event_id=?',(eid,)).fetchone()
            rows=json.loads(zlib.decompress(raw[0])) if raw else []
            kernel=[x for x in rows if x['kind']=='kernel']
            for x in kernel:
                name=x['name']; kernels[name]+=x['us']
                family='Marlin MoE' if 'marlin_moe' in name.lower() else 'Marlin dense' if 'marlin::marlin' in name.lower() else 'other kernels'
                families[family]+=x['us']
            captures.append(dict(id=eid,step=step,end_event=ts/1000,start=p.get('capture_start'),end=p.get('capture_end'),status=p['status'],kernels=len(kernel),activities=len(rows),kernel_sum_us=sum(x['us'] for x in kernel)))
    rows=[]
    for k,b in batches.items(): rows.append({**b,'gpu_ms':gpu.get(k)})
    write_csv(folder/'batches.csv',rows)
    width=collections.Counter(b['width'] for b in rows)
    waitbatch=[b for b in rows if b['waiting']>0]
    probe=next((r for r in jl(folder/'requests.jsonl') if r.get('diag') and r.get('first')),None)
    probe_timing=None
    if probe:
        marks=db.execute("select min(ts) from event where kind='member' and req=? and ts between ? and ?",(probe['id'],*bounds)).fetchone()
        if marks and marks[0]:
            admitted=marks[0]/1000
            probe_timing=dict(dispatch_to_first_scheduled_s=admitted-probe['sent'],first_scheduled_to_first_content_s=probe['first']-admitted,ttft_s=probe['first']-probe['sent'])
    return dict(probe_timing=probe_timing,waits=waits,counts=stats,width=width,width_with_waiting=collections.Counter(b['width'] for b in waitbatch),
        running_with_waiting=collections.Counter(b['running'] for b in waitbatch),max_waiting=max((b['waiting'] for b in rows),default=None),
        peak_kv=max((b['kv'] for b in rows),default=None),gpu50_ms=q(gpu.values(),50),gpu95_ms=q(gpu.values(),95),
        queue_gpu50_ms=q((b['gpu_ms'] for b in waitbatch if b['gpu_ms'] is not None),50),captures=captures,kernel_family_summed_us=families,top_kernel_summed_us=kernels.most_common(8))
if __name__=='__main__':
    summaries=[]; all_names=set(); traces={}
    for f in sorted((R/'results').glob('*/*/summary.json')):
        s,n,tr=stage(f.parent); summaries.append(s); all_names.update(n)
        db=R/'traces'/s['image']/'profiling.sqlite'
        if db.exists() and (s['stage'].startswith('burst') or s['stage'].startswith('short') or s['stage']=='kernel-smoke'):
            traces[s['image']+'/'+s['stage']]=trace(db,f.parent)
    timeline=[]
    for s in summaries:
        def mark(ts,event,**meta):
            timeline.append(dict(ts=ts,image=s['image'],stage=s['stage'],event=event,**meta))
        mark(s['start'],'arrivals_start',offered=s['rate'])
        mark(s['start']+s['offer_window'],'offer_window_end')
        mark(s['end'],'last_request_terminal')
        if s['stage'].startswith('short') and s['tt95'] is not None and s['tt95']>1:
            mark(s['end'],'stage_p95_breach',p95=s['tt95'])
        folder=R/'results'/s['image']/s['stage']
        if (folder/'events.jsonl').exists():
            for e in jl(folder/'events.jsonl'):mark(e['ts'],e['event'],request_id=e['id'])
        if s['stage'].startswith('burst'):
            requests=sorted(jl(folder/'requests.jsonl'),key=lambda r:r['i'])
            for phase in ['before','overload','return']:
                first=next(r for r in requests if r['phase']==phase)
                mark(first['scheduled'],'phase_'+phase,offered=first['rate'])
                if phase=='return' and s['recovery_s'] is not None:mark(first['scheduled']+s['recovery_s'],'recovered')
        for e in traces.get(s['image']+'/'+s['stage'],{}).get('captures',[]):
            if e['start'] is not None:mark(e['start'],'gpu_capture_start',step=e['step'])
            if e['end'] is not None:mark(e['end'],'gpu_capture_end',step=e['step'],kernels=e['kernels'])
    for image in {s['image'] for s in summaries}:
        byrate=collections.defaultdict(list)
        for s in summaries:
            if s['image']==image and s['stage'].startswith('short-') and s['tt95'] is not None and s['tt95']>1:byrate[s['rate']].append(s)
        confirmations=[sorted(group,key=lambda s:s['end'])[1] for group in byrate.values() if len(group)>=2]
        if confirmations:
            s=min(confirmations,key=lambda s:s['end'])
            timeline.append(dict(ts=s['end'],image=image,stage=s['stage'],event='first_repeatable_breach_confirmed',offered=s['rate'],p95=s['tt95']))
    write_csv(R/'timeline.csv',sorted(timeline,key=lambda x:x['ts']))
    write_csv(R/'results.csv',summaries)
    (R/'metrics-names.txt').write_text('\n'.join(sorted(all_names))+'\n')
    (R/'trace-summary.json').write_text(json.dumps(traces,indent=2))
