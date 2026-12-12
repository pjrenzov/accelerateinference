"""Check the portable bundle or use --raw in the VM evidence tree to reopen primary data."""
import argparse
import gzip
import hashlib
import json
import math
import sqlite3
import subprocess
import zlib
from pathlib import Path

import audit as a

def close(actual,expected,tolerance=.001):
    assert abs(actual-expected)<=tolerance,(actual,expected)

def percentile(values,p):
    ordered=sorted(values)
    pos=p*(len(ordered)-1)
    return ordered[math.floor(pos)]*(1-pos%1)+ordered[math.ceil(pos)]*(pos%1)

def verify_stage(run,raw):
    for path in run['archived_source_hrefs'].values():assert (a.D/path).is_file(),path
    rows=run['requests']
    l1=run['L1']
    assert [r['index'] for r in rows]==list(range(l1['n']))
    assert len({r['request_id'] for r in rows})==len(rows)
    assert sum(r['status']=='timeout' for r in rows)==l1['timeouts']
    assert sum(r['first_ms'] is not None for r in rows)==l1['visible']
    assert sum((r['first_ms'] or 0)>1000 for r in rows)==l1['visible_over_1s']
    assert sum(r['status']=='timeout' and r['first_ms'] is None and r['terminal_ms']>1000 for r in rows)==l1['censored_over_1s']
    ok=[r['first_ms'] for r in rows if r['status']=='ok']
    assert len(ok)==l1['completed']
    if run['role']!='diagnostic':
        close(l1['completed_p50_ms'],percentile(ok,.5))
        close(l1['completed_p95_ms'],percentile(ok,.95))
        floor=[r['first_ms'] if r['first_ms'] is not None else r['terminal_ms'] if r['status']=='timeout' else 0 for r in rows]
        close(l1['arrival_p95_floor_ms'],percentile(floor,.95))
    else:
        assert 'completed_p95_ms' not in l1
    pick=run['selected']
    assert pick['run']==run['id'] and rows[pick['request_index']]['request_id']==pick['request_id']
    assert 0<=pick['native_sample_index']<len(run['L2'])
    if raw:
        src=a.R/run['source']
        for path in run['source_files'].values():assert (a.R/path).is_file(),path
        h=a.read(src/'summary.json');req=a.read(src/'requests.json');plan=a.read(src/'plan.json')
        assert len(rows)==len(req)==len(plan)
        for out,r,p in zip(rows,req,plan):
            assert out['index']==p['index']==r['index'] and out['request_id']==p['id']==r['id']
            assert out['sha256']==p['sha256'] and out['status']==r['status']
            for k,k2 in [('first','first_ms'),('sent','sent_ms'),('end','terminal_ms')]:
                if r[k] is None:assert out[k2] is None
                else:close(out[k2],(r[k]-h['start'])*1000)
        with gzip.open(src/'metrics.jsonl.gz','rt') as f:
            frames=list(map(json.loads,f))
        assert len(frames)==len(run['L2'])
        for (ts,status,body),sample in zip(frames,run['L2']):
            close((ts-h['start'])*1000,sample['ms'])
            assert status==sample['http']
            for native in ('num_requests_running','num_requests_waiting','kv_cache_usage_perc','num_preemptions_total'):
                values=[float(l.split()[-1]) for l in body.splitlines() if l.startswith('vllm:'+native+'{')]
                if values:close(sum(values),sample[native])
    if run['L3'] is None:
        assert pick['step'] is None and not run['L4']
        return
    batches={b['step']:b for b in run['L3']['batches']}
    selected=batches[pick['step']]
    assert selected['cuda_event']==pick['cuda_event_id'] and selected['event']==pick['stage_event_id']
    assert any(m[:2]==[pick['request_index'],pick['member_event_id']] for m in selected['members'])
    for b in batches.values():
        assert len(b['members'])==b['width'] and sum(m[2]+m[3] for m in b['members'])==b['tokens']
    if raw:
        db=sqlite3.connect((a.R/run['L3']['source']).as_uri()+'?immutable=1',uri=True)
        for b in batches.values():
            events={i:(k,r,json.loads(v)) for i,k,r,v in db.execute('select id,kind,req,payload from event where step=?',(b['step'],))}
            assert events[b['event']][0]=='batch' and events[b['cuda_event']][0]=='gpu'
            close(events[b['cuda_event']][2]['ms'],b['shared_cuda_ms'])
            for ix,mid,pref,dec,ctx in b['members']:
                k,r,v=events[mid]
                assert k=='member' and r==rows[ix]['request_id'] and (v['prefill'],v['tokens'],v['context'])==(pref,pref+dec,ctx)
    for cap in run['L4']:
        assert cap['step'] in batches and cap['capture_end_ms']>=cap['capture_start_ms']
        assert cap['kernels'] and cap['union_us']<=cap['kernel_span_us']+.001
        assert cap['sum_us']+.001>=cap['union_us']
        assert all(0<=k[0]<len(cap['names_and_families']) and k[2]>=0 and k[3]>0 for k in cap['kernels'])
        if raw:
            q="""SELECT c.compressed,e.payload FROM event e JOIN capture_raw c ON c.event_id=e.id
                 WHERE e.id=? AND e.step=? AND e.kind='capture'"""
            blob,v=db.execute(q,(cap['event_id'],cap['step'])).fetchone()
            assert a.kernels(blob,json.loads(v))['kernels']==cap['kernels']
    if raw:db.close()
    if run['role']=='diagnostic':
        assert 1<=len(run['L4'])<=2
        assert any(c['event_id']==pick['capture_event_id'] and c['step']==pick['step'] for c in run['L4'])
        assert any(m[0]==pick['request_index'] and m[2]>0 for m in selected['members'])
        assert selected['scheduled_ms']>1000

def main(raw):
    index=a.read(a.D/'incidents.json')
    assert len(index['cases'])==4
    runs=0;caps=0
    for entry in index['cases']:
        case=a.read(a.D/entry['href'])
        assert case['case']==entry['id']
        by_id={r['id']:r for r in case['runs']}
        assert len(by_id)==len(case['runs'])
        for r in by_id.values():
            verify_stage(r,raw);runs+=1;caps+=len(r['L4'])
        for link in case['relationships']:
            src=by_id[link['source_run']];dest=by_id[link['target_run']]
            same=all((r['index'],r['target'],r['limit'],r['sha256'])==(s['index'],s['target'],s['limit'],s['sha256']) for r,s in zip(src['requests'],dest['requests'],strict=True))
            assert same==link['verified_all_indices_and_hashes']
            assert (link['relationship']=='matched replay')==same
            if same:
                assert src['deadline_s']==dest['deadline_s'] and src['mode']==dest['mode']
                assert src['selected']['request_index']==dest['selected']['request_index']==link['request_index']
            assert link['prefix_hits_equal']==(src['native_summary']['prefix_hits']==dest['native_summary']['prefix_hits'])
            def selected_shape(r):
                if not r['L3']:return None
                b=next(x for x in r['L3']['batches'] if x['step']==r['selected']['step'])
                return sorted([m[0],*m[2:]] for m in b['members'])
            left,right=map(selected_shape,(src,dest))
            assert link['selected_batch_composition_equal']==(left==right if left and right and same else None)
    if (a.D/'ten-user-audit.json').is_file():
        audit=a.read(a.D/'ten-user-audit.json')
        known={s['run']:s for s in audit['stages']}
        for pair in audit['comparisons']:
            left,right=known[pair['a']],known[pair['b']]
            assert left['input_signature']==right['input_signature']
            if pair['relation']=='matched replay':
                assert pair['identical_ordered_member_and_token_shapes'] and pair['same_serving_arm'] and pair['same_deadline']
    return {'verified_cases':4,'verified_stages':runs,'verified_capture_events':caps,'raw_reopened':raw}

def pinned_archives(manifest):
    """Verify every archived primary source against its actual Git object and VM checksum."""
    tree=subprocess.check_output(['git','ls-tree','-r','-z',manifest['base_commit'],'--','output/raon-stress','output/raon-tail'],cwd=a.R)
    objects={}
    for entry in tree.split(b'\0'):
        if entry:
            header,path=entry.split(b'\t',1)
            objects[path.decode()]=header.split()[2].decode()
    count=0
    missing=[]
    for path,expected in manifest['primary_sha256'].items():
        if not path.startswith(('output/raon-stress/','output/raon-tail/')):
            continue
        if path not in objects:
            missing.append(path)
            continue
        data=(a.R/path).read_bytes()
        assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==objects[path],path
        assert hashlib.sha256(data).hexdigest()==expected,path
        count+=1
    return {'archive_files_matching_git_and_vm':count,'vm_only_archived_files':missing}

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--raw',action='store_true')
    parser.add_argument('--archive',action='store_true')
    args=parser.parse_args()
    result=main(args.raw)
    if (a.D/'manifest.json').exists():
        manifest=a.read(a.D/'manifest.json')
        for path,sha in manifest['portable_sha256'].items():assert a.sha(a.D/path)==sha,path
        if args.archive:result.update(pinned_archives(manifest))
        if args.raw:
            for path,sha in manifest['primary_sha256'].items():assert a.sha(a.R/path)==sha,path
    print(json.dumps(result))
