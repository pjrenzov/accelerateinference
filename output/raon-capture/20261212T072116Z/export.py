"""Compile public incident data directly from archived requests and sealed VM snapshots."""
from collections import Counter
from pathlib import Path
import hashlib
import os
import json
import statistics
from datetime import datetime
import audit as a
from ten_user import build as ten_user

D=a.D
P=D/'private'
CASES=(124,256,97,193)
def original_tags(width):
    if width==124:return [(a.S,'standard','random-021'),(a.S,'randomprof','random-021'),(a.S,'edgebase','random-021')]
    if width==256:return [(a.S,'edgebase','endpoint-256-by-256')]
    return [(a.T,'stockplain',f'width-{width}-{i}') for i in range(3)]

def run_data(folder,dbpath,label,role):
    trace=a.Trace(dbpath) if dbpath else None
    run=a.stage(folder,trace)
    run.update(id=label,role=role,stage=folder.name)
    run['run']=label
    run['drilldown_relationship']={'L1_to_L2':'same execution','L2_to_L3':'same execution' if trace else 'unavailable','L3_to_L4':'same execution' if run['L4'] else 'unavailable'}
    run['serving']={'model':'Raon-1-mini NVFP4','engine_commit':'7dcdc8a35f1d76a03fa74af6c022ff6be0ef3bf0','sequence_slots':256,
                    'max_batched_tokens':4096,'max_context':100128,'gpu_memory_utilization':0.78,'async_scheduling':True,'prefix_caching':True,'chunked_prefill':True,
                    'temperature':0,'ignore_eos':True,'thinking':False,'stream':True,'seed_template':'raon-sweep-v1/{original_tag}/0/{request_index}',
                    'concurrency':len(run['requests']),'client_pool':280 if folder.parent.name not in ('stockplain',) else 256}
    run['sampling']={'nominal_interval_ms':1000,'actual_intervals_ms':[s['interval_ms'] for s in run['L2'][1:]],
                     'failed_scrapes':sum(s['http']!=200 for s in run['L2']),'note':'Terminal and drain scrapes can be closer together.'}
    run['source_files']={'L1':run['source']+'/requests.json','gate_and_settings':run['source']+'/summary.json','inputs':run['source']+'/plan.json','L2':run['source']+'/metrics.jsonl.gz'}
    if trace:
        run['trace_integrity']=trace.check
        run['source_files']['L3']=run['source_files']['L4']=trace.path
    run['provenance_href']='manifest.json'
    run['archived_source_hrefs']={key:os.path.relpath(a.R/path,D) for key,path in run['source_files'].items() if path.startswith(('output/raon-stress/','output/raon-tail/'))}
    ordered=[[r['index'],r['sha256'],r['target'],r['limit']] for r in run['requests']]
    run['input_signature']=hashlib.sha256(json.dumps(ordered).encode()).hexdigest()
    run['prior_stages_in_process']=[p.parent.name for p in a.history(folder.parent) if a.read(p)['start']<a.read(folder/'summary.json')['start']]
    return run

def choose(run,index):
    req=run['requests'][index]
    batches=(run['L3'] or {}).get('batches',[])
    selected=[b for b in batches if any(m[0]==index and m[2]>0 for m in b['members'])]
    deep=next(((c,b) for c in run['L4'] for b in selected if b['step']==c['step']),None)
    batch=deep[1] if deep else (selected[0] if selected else None)
    at=batch['scheduled_ms'] if batch else req['first_ms']
    if at is None:at=req['terminal_ms']
    samples=run['L2']
    ix=min(range(len(samples)),key=lambda n:abs(samples[n]['ms']-at))
    return dict(run=run['id'],request_index=index,request_id=req['request_id'],same_execution=True,first_ms=req['first_ms'],native_sample_index=ix,
                native_sample_offset_from_selection_ms=samples[ix]['ms']-at,stage_event_id=batch['event'] if batch else None,
                member_event_id=next(m[1] for m in batch['members'] if m[0]==index) if batch else None,
                step=batch['step'] if batch else None,cuda_event_id=batch['cuda_event'] if batch else None,capture_event_id=deep[0]['event_id'] if deep else None,
                batch_scheduled_ms=batch['scheduled_ms'] if batch else None)
def shape(run,pick):
    batch=next((b for b in (run['L3'] or {}).get('batches',[]) if b['event']==pick['stage_event_id']),None)
    return sorted([m[0],m[2],m[3],m[4]] for m in batch['members']) if batch else None

def incident(width):
    runs=[]
    for root,arm,tag in original_tags(width):
        snapshot=root/'traces'/arm/'profiling.sqlite'
        role='original' if width!=124 or arm=='standard' else 'archived_monitoring'
        runs.append(run_data(root/'results'/arm/tag,snapshot if snapshot.exists() else None,f'{root.name}/{arm}/{tag}',role))
    if width==124:
        tag='random-021'
        runs.append(run_data(P/'results/diag256'/tag,P/'snapshots/diag256.sqlite',f'{D.name}/diag256/{tag}','conditioning_monitor'))
    if width in (97,193):
        for i in range(3):
            tag=f'width-{width}-{i}'
            runs.append(run_data(P/'results/monitor'/tag,P/'snapshots/monitor.sqlite',f'{D.name}/monitor/{tag}','monitoring'))
    label=f'diag{width}'
    dirs=[f.parent for f in (P/'results'/label).glob('*/plan.json') if any(r['id'].startswith('rpfeed') for r in a.read(f))]
    assert len(dirs)==1
    tag=dirs[0].name
    diag=run_data(dirs[0],P/'snapshots'/(label+'.sqlite'),f'{D.name}/{label}/{tag}','diagnostic')
    runs.append(diag)
    index=next(r['index'] for r in diag['requests'] if r['request_id'].startswith('rpfeed'))
    links=[];picks=[]
    indices={}
    for run in runs[:-1]:
        if run['selected']:
            indices[run['input_signature']]=run['selected']['index']
    indices[diag['input_signature']]=index
    for run in runs:
        pick_index=indices[run['input_signature']]
        pick=choose(run,pick_index)
        run['selected']=pick
        picks.append(pick)
        if width==124 and run['L3']:
            absent=[r for r in run['requests'] if r['status']=='timeout' and not r['scheduled']]
            run['timeout_accounting']={
                'timed_out_never_observed_in_batch':len(absent),
                'timed_out_with_scheduler_membership':sum(r['status']=='timeout' and r['scheduled'] for r in run['requests']),
                'visible_before_timeout':sum(r['status']=='timeout' and r['first_ms'] is not None for r in run['requests'])}
            if absent:
                waiting=absent[-1]
                enqueue=next(e for e in waiting['events'] if e[0]=='enqueue')
                finish=next(e for e in waiting['events'] if e[0]=='finish')
                batch=next(b for b in run['L3']['batches'] if enqueue[2]<=b['scheduled_ms']<=min(finish[2],waiting['terminal_ms']))
                run['timeout_accounting']['example']={
                    'request_index':waiting['index'],'request_id':waiting['request_id'],'enqueue_event':enqueue[1],
                    'finish_event':finish[1],'finish_status':finish[3]['status'],'observed_deferral_reasons':waiting['observed_deferrals'],
                    'concurrent_batch_event':batch['event'],'concurrent_cuda_event':batch['cuda_event'],
                    'relationship':'same execution, concurrent work on other requests; no GPU attribution to this timed-out request'}
    for source_index,source in enumerate(runs):
        for dest in runs[source_index+1:]:
            matched=source['input_signature']==dest['input_signature']
            left,right=shape(source,source['selected']),shape(dest,dest['selected'])
            links.append(dict(source_run=source['id'],target_run=dest['id'],relationship='matched replay' if matched else 'related workload',
                              verified_all_indices_and_hashes=matched,deadline_and_prompt_mode_equal=source['deadline_s']==dest['deadline_s'] and source['mode']==dest['mode'],
                              native_cache_config_equal=source['L2'][0].get('cache_config')==dest['L2'][0].get('cache_config'),
                              prefix_hits_equal=source['native_summary']['prefix_hits']==dest['native_summary']['prefix_hits'],
                              request_index=source['selected']['request_index'] if matched else None,
                              selected_batch_composition_equal=left==right if left and right and matched else None))
    archived=[r for r in runs if r['role']=='original']
    median=statistics.median(r['L1']['completed_p95_ms'] for r in archived)
    anchor=min(archived,key=lambda r:abs(r['L1']['completed_p95_ms']-median))
    clean=[r for r in runs if r['role']=='monitoring']
    representative=None
    if clean:
        middle=statistics.median(r['L1']['completed_p95_ms'] for r in clean)
        matching=next(r for r in clean if r['stage']==tag)
        representative=dict(monitoring_median_burst_p95_ms=middle,chosen_monitoring_run=matching['id'],
                            chosen_clean_p95_ms=matching['L1']['completed_p95_ms'],
                            absolute_distance_from_median_ms=abs(middle-matching['L1']['completed_p95_ms']),
                            reproduced_in_all_repeats=all(r['L1']['arrival_p95_ms']>1000 for r in clean))
    return dict(case=f'users-{width}',representative_repeat=representative,provisional_target_ms=1000,original_anchor=anchor['id'],original_completed_median_burst_p95_ms=median,runs=runs,relationships=links,
                drilldown=picks,selection='Diagnostic marker targets a scheduled late prefill. Width tag chosen nearest median monitoring breach. Every stage has its own burst gate.',
                fidelity='Fresh worker and original compiler-cache seed per session. Reproduced standard/edge warm-ups, width controls or overload/recovery probes. Native block counts and token capacity are in the initial cache_config sample. Omitted unrelated intervening edge/quality/confirmation measurements. Prior stages and actual prefix hits per run are exported.',
                missing='Original plain runs have no request-level scheduler or kernel attribution.' if width!=256 else 'Original profiled endpoint has no deep trace.')

def capture_stages():
    inventory=[]
    for label in ('monitor','diag97','diag193','diag124','diag256'):
        db=a.Trace(P/'snapshots'/(label+'.sqlite'))
        for h in a.history(P/'results'/label):
            data=a.stage(h.parent,db)
            tag=h.parent.name
            requests=data['requests']
            if data['L4']:
                role='diagnostic'
            elif tag.startswith(('warm-','edge-warm-')):
                role='warm-up'
            elif label=='monitor' and tag.startswith(('width-97-','width-193-')):
                role='monitoring'
            else:
                role='conditioning'
            inventory.append(dict(run=f'{D.name}/{label}/{tag}',role=role,arm='stock plus profiler',stage=tag,
                        source=data['source'],snapshot=db.path,deadline_s=data['deadline_s'],**data['L1'],
                        input_plan_sha256=a.sha(h.parent/'plan.json'),native=data['native_summary'],
                        dispatch_release_to_last_ms=data['dispatch_release_to_last_ms'],burst_duration_ms=data['run_duration_ms'],
                        drain_to_last_sample_ms=data['last_sample_minus_terminal_ms'],L2_samples=len(data['L2']),
                        L3_scheduled=sum(r['scheduled'] for r in requests),L3_batches=len(data['L3']['batches']),L4_verified=len(data['L4'])))
    return inventory

def main():
    index=dict(schema_version=1,archive_commit='e0b2f3dcd98d673f7b90ebb6ea4f5eb74d2b884c',run_id=D.name,cases=[],
        definitions=dict(L1='Gate release to first non-whitespace streamed content. Completed p50/p95 use linear interpolation. All-arrival floor assigns timeouts with unknown first content their observed censoring time. Timed-out requests with visible content retain their observed times.',
            L2='Native process-wide scrapes timestamped at collection start. Gauges are samples. Counter rates span adjacent successful scrapes. Queue, prefill and decode sums/counts are cumulative histograms, in seconds and observations.',
            L3='Same SQLite execution only. Event IDs are local to a snapshot. Full CUDA-event durations are shared across batch members. An enqueue with no member has no observed forward. Missing wait reasons are unknown.',
            L4='Raw zlib JSON joined on capture event ID and scheduler step. Kernel offsets are microseconds from first device kernel; host capture bounds are relative to this replay gate. Summed durations count overlaps. The union measures covered kernel intervals. Hardware counters were not collected.',
            source_paths='Raw source paths are relative to the evidence root. Archived files resolve at the base commit. New private files resolve in the VM evidence root listed in manifest.json. Case file links below are relative to this index.'))
    for width in CASES:
        val=incident(width);name=f'users-{width}.json';a.put(D/name,val)
        index['cases'].append(dict(id=val['case'],href=name))
    a.put(D/'incidents.json',index)
    a.put(D/'capture-stages.json',capture_stages())
    a.put(D/'ten-user-audit.json',ten_user(a.read(D/'archive-audit.json')))
if __name__=='__main__':main()
