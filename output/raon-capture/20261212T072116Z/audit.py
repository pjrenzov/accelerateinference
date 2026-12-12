"""Read-only extraction from the pinned archives and the private VM evidence tree."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import hashlib
import json
import math
import re
import sqlite3
import zlib

D = Path(__file__).resolve().parent
R = D.parents[2]
S = R / 'output/raon-stress/20261211T194157Z'
T = R / 'output/raon-tail/20261211T221703Z'
A = R / 'output/raon-a100/20261211T163218Z'

def rel(path):
    return str(path.relative_to(R))

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()

def read(path):
    return json.loads(path.read_text())

def put(path, data):
    path.write_text(json.dumps(data, allow_nan=False, separators=(',', ':'))+'\n')

def q(values, fraction=.95):
    if not values:
        return None
    ordered = sorted(values)
    i = (len(values)-1)*fraction
    return ordered[int(i)] + (i % 1)*(ordered[math.ceil(i)]-ordered[int(i)])

def history(arm):
    return sorted(arm.glob('*/summary.json'), key=lambda p: read(p)['start'])

def family(name):
    for pattern,label in [('marlin_moe','Marlin MoE'), ('marlin','Marlin dense'),
                          ('gemm|ampere_bf16|cublas','GEMM'), ('mhc','mHC'),
                          ('flash|attention|fmha','Attention'), ('gated_delta|chunk_|rda','Recurrent')]:
        if re.search(pattern,name,re.I):
            return label
    return 'Other'

def kernels(blob, meta):
    activity = json.loads(zlib.decompress(blob))
    assert len(activity) == meta['count'] and meta['status'] == 'recorded'
    device = sorted((e for e in activity if e['kind']=='kernel' and e['device']==0),key=lambda e:e['ts'])
    assert device
    names, operators, events = {}, {}, []
    start = end = device[0]['ts']
    covered = 0.0
    attributed = 0.0
    for k in device:
        assert k['name'] and k['us']>0 and math.isfinite(k['ts']) and math.isfinite(k['us'])
        begin, finish = k['ts'], k['ts']+k['us']
        covered += max(0,finish-max(begin,end))
        end = max(end,finish)
        op_index = None
        if k.get('op'):
            op_index = operators.setdefault(k['op'],len(operators))
            attributed += k['us']
        events.append([names.setdefault(k['name'],len(names)),k['stream'],round(begin-start,5),k['us'],op_index])
    return dict(names_and_families=[[n,family(n)] for n in names],operators=list(operators),
                columns=['name_index','stream','from_first_kernel_us','duration_us','operator_index'],kernels=events,
                linked_operators=sum(e[4] is not None for e in events),operator_linked_sum_us=attributed,
                raw_activity_count=len(activity),raw_activity_kinds=dict(Counter(e['kind'] for e in activity)),
                kernel_span_us=end-start,union_us=covered,sum_us=sum(k['us'] for k in device))

class Trace:
    def __init__(self,path):
        self.path = rel(path)
        self.req = defaultdict(list)
        self.steps = defaultdict(dict)
        self.caps = {}
        wal = Path(str(path)+'-wal')
        assert not wal.exists() or not wal.stat().st_size
        db = sqlite3.connect(path.as_uri()+'?immutable=1',uri=True)
        try:
            assert db.execute('pragma integrity_check').fetchone()==('ok',)
            offsets, counts, drops = [], Counter(), 0
            for i,t,m,k,r,s,encoded in db.execute('select id,ts,mono,kind,req,step,payload from event order by id'):
                v = json.loads(encoded)
                counts[k] += 1
                offsets.append(t-m/1e6)
                drops += v.get('dropped_before',0)
                if r:
                    self.req[r].append((k,i,t,v,s))
                if s:
                    step = self.steps[s]
                    if k=='member':
                        step.setdefault('members',[]).append((r,i,v))
                    else:
                        assert k not in step
                        step[k] = (i,t,v)
            for s,i,blob in db.execute("select e.step,e.id,c.compressed from event e join capture_raw c on e.id=c.event_id where e.kind='capture'"):
                step = self.steps[s]
                assert step['capture'][0]==i and {'members','batch','gpu'}<=step.keys()
                self.caps[s] = kernels(blob,step['capture'][2])
            assert len(self.caps)==counts['capture']==db.execute('select count(*) from capture_raw').fetchone()[0]
            self.check = dict(counts=counts,reported_drops=drops,clock_offset_range_ms=max(offsets)-min(offsets),
                              verified_blobs=len(self.caps),unpaired_steps=sum(not {'batch','gpu','members'}<=x.keys() for x in self.steps.values()))
        finally:
            db.close()

NATIVE = re.compile('num_requests_(running|waiting)|kv_cache_usage_perc|num_preemptions_total|prefix_cache_(hits|queries)_total|(prompt|generation)_tokens_total|request_(queue|prefill|decode)_time_seconds_(sum|count)')

def metrics(folder,gate):
    samples = []
    with gzip.open(folder/'metrics.jsonl.gz','rt') as f:
        for line in f:
            ts,status,body = json.loads(line)
            sample = dict(ms=round((ts-gate)*1000,4),http=status)
            for row in body.splitlines():
                if not row.startswith('vllm:'):
                    continue
                k = re.split('[{ ]',row[5:],maxsplit=1)[0]
                if k=='cache_config_info' and not samples:
                    config=dict(re.findall(r'([A-Za-z_]+)="([^"]*)"',row))
                    wanted=('block_size','mamba_cache_mode','num_gpu_blocks','kv_cache_size_tokens','gpu_memory_utilization','enable_prefix_caching')
                    sample['cache_config']={name:config[name] for name in wanted if name in config}
                if k=='num_requests_waiting_by_reason':
                    reason = re.search(r'reason="([^"]+)"',row)
                    if reason:
                        sample.setdefault('waiting_by_reason',{})[reason[1]] = float(row.split()[-1])
                if NATIVE.fullmatch(k):
                    sample[k] = sample.get(k,0)+float(row.split()[-1])
            if samples:
                prev = samples[-1]
                dt = sample['interval_ms'] = sample['ms']-prev['ms']
                for typ in ('prompt','generation'):
                    k = typ+'_tokens_total'
                    if k in sample and k in prev and dt>0:
                        sample[typ+'_tokens_per_s'] = (sample[k]-prev[k])*1000/dt
            samples.append(sample)
    return samples

def client_summary(rows, diagnostic):
    good = [r['first_ms'] for r in rows if r['status']=='ok']
    visible = [r['first_ms'] for r in rows if r['first_ms'] is not None]
    censored = [r['terminal_ms'] for r in rows if r['first_ms'] is None and r['status']=='timeout']
    sent = [r['sent_ms'] for r in rows]
    summary = dict(n=len(rows),completed=len(good),timeouts=sum(r['status']=='timeout' for r in rows),
                   visible=len(visible),visible_over_1s=sum(t>1000 for t in visible),censored_over_1s=sum(t>1000 for t in censored),
                   dispatch_spread_ms=max(sent)-min(sent),known_over_1s=sum(t>1000 for t in visible+censored))
    if not diagnostic:
        floors = visible+censored+[0]*(len(rows)-len(visible)-len(censored))
        summary.update(completed_p50_ms=q(good,.5),completed_p95_ms=q(good),
                       arrival_p50_ms=q(visible,.5) if len(visible)==len(rows) else None,arrival_p50_floor_ms=q(floors,.5),
                       arrival_p95_ms=q(visible) if len(visible)==len(rows) else None,arrival_p95_floor_ms=q(floors))
    return summary

def stage(folder, db):
    h,plan,raw = (read(folder/name) for name in ('summary.json','plan.json','requests.json'))
    gate = h['start']
    def client_ms(ts):
        return round((ts-gate)*1000,5) if ts is not None else None
    def server_ms(ts):
        return round(ts-gate*1000,4)
    indices = {r['id']:r['index'] for r in plan}
    assert len(indices)==len(raw)==h['users']
    diagnostic = any(k.startswith('rpfeed') for k in indices)
    samples = metrics(folder,gate)
    rows, offsets, steps = [], [], set()
    for i,(p,x) in enumerate(zip(plan,raw)):
        assert p['id']==x['id'] and i==p['index']==x['index']
        usage = x['usage']
        row = dict(index=i,request_id=x['id'],sha256=p['sha256'],target=p['target'],limit=p['max_tokens'],
                   input=usage.get('prompt_tokens'),output=usage.get('completion_tokens'),planned_ms=0,
                   sent_ms=client_ms(x['sent']),first_ms=client_ms(x['first']),terminal_ms=client_ms(x['end']),status=x['status'])
        rows.append(row)
        if db is None:
            continue
        ev = db.req[x['id']]
        assert sum(k=='enqueue' for k,*_ in ev)==1,(folder,i)
        row['events'] = [[k,j,server_ms(ts),{} if k=='ingress' else v] for k,j,ts,v,s in ev if k in
                         ('ingress','render','enqueue','wait','preempt','finish','cache_lookup','content')]
        row['observed_deferrals'] = [v['reason'] for k,j,ts,v,s in ev if k=='wait']
        row['scheduled'] = any(k=='member' for k,*_ in ev)
        offsets.extend(server_ms(ts)-row['sent_ms'] for k,j,ts,v,s in ev if k=='ingress')
        steps.update(s for k,j,ts,v,s in ev if k=='member')

    l1 = client_summary(rows,diagnostic)
    assert l1['completed']==h['completed'] and l1['visible']==h['first_seen'] and l1['timeouts']==h['timeouts']
    if not diagnostic and l1['completed']:
        assert abs(l1['completed_p95_ms']-1000*h['p95'])<.001
    snapshot, captures = None, []
    if db:
        batches = []
        first_schedule = {}
        assert min(offsets)>-2 and max(offsets)<(h['end']-gate)*1000
        snapshot = dict(source=db.path,ingress_minus_sent_ms=[min(offsets),max(offsets)],batches=batches,
                        member_columns=['index','event_id','prefill','decode','context'])
        for s in sorted(steps,key=lambda step:db.steps[step]['batch'][1::-1]):
            step = db.steps[s]
            j,ts,v = step['batch']
            g,gt,gpu = step['gpu']
            members = [[indices[k],mid,m['prefill'],m['tokens']-m['prefill'],m['context']] for k,mid,m in step['members']]
            assert len(members)==v['width'] and sum(m[2]+m[3] for m in members)==v['tokens'] and gpu['ms']>0
            scheduled = server_ms(ts)
            for ix,*_ in members:
                first_schedule.setdefault(ix,scheduled)
            batches.append(dict(step=s,event=j,scheduled_ms=scheduled,cuda_event=g,cuda_report_ms=server_ms(gt),
                                shared_cuda_ms=gpu['ms'],members=members,**v))
            if s in db.caps:
                c,_,meta = step['capture']
                captures.append(dict(step=s,event_id=c,capture_start_ms=client_ms(meta['capture_start']),
                                     capture_end_ms=client_ms(meta['capture_end']),**db.caps[s]))
        for r in rows:
            enqueue = next(e[2] for e in r['events'] if e[0]=='enqueue')
            first = first_schedule.get(r['index'])
            r['enqueue_to_schedule_ms'] = first-enqueue if first is not None else None
    late = [r for r in rows if (r['first_ms'] or 0)>1000 and r.get('scheduled',True)]
    selection = None
    if late:
        r = max(late,key=lambda item:item['first_ms'])
        selection = dict(index=r['index'],why='Latest observed visible content above provisional target')
    native = {k:h[k] for k in ('prefix_hits','prefix_queries','peak_wait','peak_running','peak_kv','preemptions','output_tokens','server_prompt','server_generated')}
    for out,key in [('peak_wait','num_requests_waiting'),('peak_running','num_requests_running'),('peak_kv','kv_cache_usage_perc')]:
        assert abs(native[out]-max(s[key] for s in samples if key in s))<1e-8
    valid = [s for s in samples if s['http']==200]
    for out,key in [('prefix_hits','prefix_cache_hits_total'),('prefix_queries','prefix_cache_queries_total'),
                    ('preemptions','num_preemptions_total'),('server_prompt','prompt_tokens_total'),('server_generated','generation_tokens_total')]:
        assert abs(native[out]-(valid[-1][key]-valid[0][key]))<1e-8
    assert native['output_tokens']==sum((r['output'] or 0) for r in rows if r['status']=='ok')
    duration = (h['end']-gate)*1000
    return dict(run='/'.join((folder.parents[2].name,folder.parent.name,folder.name)),source=rel(folder),
                role='diagnostic' if diagnostic else 'monitoring' if db else 'plain',mode=h['mode'],deadline_s=h['deadline_s'],
                L1=l1,requests=rows,L2=samples,L3=snapshot,L4=captures,selected=selection,native_summary=native,
                dispatch_release_to_last_ms=h['dispatch_spread_ms'],first_visible_sample_count=l1['visible'],run_duration_ms=duration,
                last_sample_minus_terminal_ms=samples[-1]['ms']-duration,clock='ms from client burst gate; server event timestamps quantized to 1 ms',
                usage_mismatches=[r['index'] for r in rows if r['status']=='ok' and (r['input'],r['output'])!=(r['target'],r['limit'])])
