"""Seal source manifests and validate all public references after service restoration."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import re
import shutil
import audit as a
import export
import report
import validate

D=a.D
P=D/'private'
def fingerprint(paths):
    return {a.rel(p):a.sha(p) for p in sorted(set(paths)) if p.is_file()}

def verify_proposals():
    for p in a.read(D/'proposals.json'):
        assert p['status']=='pending_approval' and p['executed'] is False
        e=p['evidence']
        case=a.read(D/e['file'])
        r=next(r for r in case['runs'] if r['id']==e['diagnostic'])
        pick=r['selected']
        assert e['step']==pick['step'] and e['cuda_event']==pick['cuda_event_id'] and e['selected_member_event']==pick['member_event_id']
        assert e['capture_event']==pick['capture_event_id']
        assert p['budget']['gpu_minutes']>0
    for file in ('incidents.json','coverage.md'):
        content=(D/file).read_text()
        for path in re.findall(r'\]\(([^)]+)\)',content):
            assert (D/path).is_file() or path in ('manifest.json','validation.json','SHA256SUMS')

def seal():
    assert a.read(D/'restoration.json')['stream_completed']
    shutil.copyfile(P/'phases.log',D/'phases.log')
    export.main()
    checked=validate.main(raw=True)
    gpu=report.make()
    verify_proposals()
    a.put(D/'validation.json',dict(**checked,proposal_links_verified=True,source_commit='e0b2f3dcd98d673f7b90ebb6ea4f5eb74d2b884c',
        checks=['gate, request status, streamed-content times and percentiles recomputed','native scrape counts, occupancy and timestamps reopened',
                'every exported member event, step and CUDA event reopened','all capture IDs, zlib blobs, device kernels and offsets reopened',
                'ordered prompt hashes, deadlines, membership and token shape compared separately','proposal links resolved']))
    inventory=a.read(D/'archive-audit.json')
    primary=[]
    primary.extend(P.glob('results/*/*/*'))
    primary.extend(P.glob('snapshots/*.sqlite'))
    primary.extend(P.glob('data/*/db/profiling.sqlite*'))
    primary.append(P/'pre-reservation-audit.json')
    primary.extend(P.glob('logs/*'))
    primary.extend(P.glob('*.py'))
    primary.extend([P/'phases.log',D/'observation.log'])
    logs={}
    for s in inventory['stages']:
        stage=a.R/s['source']
        primary.extend(stage.glob('*'))
        if s['snapshot']:primary.append(a.R/s['snapshot'])
        archive=stage.parents[2]
        log=archive/'export-logs'/(stage.parent.name+'.log')
        if log.exists() and a.rel(log) not in logs:
            data=log.read_text()
            logs[a.rel(log)]={key:data.lower().count(key) for key in ('raon profiling dropped','unable to start diagnostic capture','unable to read diagnostic capture','enginecore encountered an issue')}
            primary.append(log)
    for root in (a.S,a.T):
        for arm in {s['arm'] for s in inventory['stages'] if s['source'].startswith(a.rel(root)+'/')}:
            primary.extend((root/'results'/arm).glob('*/summary.json'))
        primary.extend(root.glob('scripts/*.py'))
        primary.extend(root.glob('scripts/*.sh'))
        primary.extend(root/p for p in ('random-manifest.json','tokenizer-calibration.json','model-revisions.json','standard-provenance.json','image-ids.txt','gpu-inventory.txt','randomprof-timeline.json'))
    portable=list(D.glob('*.py'))+list(D.glob('scripts/*.py'))+list(D.glob('scripts/*.sh'))+[D/'phases.log',D/'coverage.md',D/'stage-coverage.md',D/'.gitignore']
    portable+=list(p for p in D.glob('*.json') if p.name!='manifest.json')
    portable=[p for p in portable if not p.name.startswith('._')]
    cfg={}
    for p in P.glob('logs/*-launch.txt'):
        image,cmd=p.read_text().strip().split(' ',1)
        args=json.loads(cmd)
        assert image=='sha256:0d2697995c9ad5436b4f0bb73d4063397e1f2094faf8e059dc2704266c87f9c1'
        assert all(flag in args for flag in ('--enable-prefix-caching','--enable-chunked-prefill','--async-scheduling'))
        for flag,v in [('--host','127.0.0.1'),('--max-model-len','100128'),('--max-num-seqs','256'),('--max-num-batched-tokens','4096'),('--gpu-memory-utilization','0.78')]:assert args[args.index(flag)+1]==v
        label=p.name.split('-')[0]
        cfg[label]=dict(image=image,launch_args=[Path(x).name if x.startswith('/home/') else x for x in args],engine=a.read(P/'logs'/(label+'-engine.json')),health=a.read(P/'logs'/(label+'-health.json')))
    assert len(cfg)==5
    manifest=dict(base_commit='e0b2f3dcd98d673f7b90ebb6ea4f5eb74d2b884c',branch='codex/raon-a100-experiments',run_id=D.name,
        private_evidence_root='~/raon-captures/'+D.name,private_run_directory='~/raon-captures/'+D.name+'/'+a.rel(D)+'/private',
        raw_file_policy='New raw workloads, metrics and SQLite snapshots remain private. Primary paths resolve against the private evidence root; archived files are also present in the base commit.',
        evidence_files='Immutable SQLite backups and requests/plan/summary/metrics files are the canonical raw sources. Also recorded are drained database sidecars, allowlisted logs and the pre-reservation audit. Compiler-cache scratch is not evidence.',
        profiler_image_inventory='image-versions.json',repo_adapter_sha256={'vm/profiling/raon_profile.py':'eb423df17e65581bd52e0c94a2fb4c3ba9a220921e356cf24a22f8d69296ae36','vm/profiling/raon_macro.py':'933aca8945e48a416a80e31faef4caf883f16509e61fec2ba1851cfcaa51449f','vm/profiling/raon_deep.py':'c7fa2b0a6b84aa27d69eb0e8a9f15af15ed5e8f9fc42c2da8ebf08b2d8a8dc80'},
        host_verification='Existing SSH endpoint accepted the archived known_hosts key with strict checking. GPU UUID matched the archived A100, the existing active service owned all GPU processes, and idle queue samples and success counter were checked before reservation.',
        gpu='one NVIDIA A100-SXM4-40GB',**gpu,runtime=cfg,model_and_adapter_hashes='verified-assets.json',
        monitor_note='The first literal log check searched for async_scheduling=True. The pinned engine prints the setting as a Python dictionary. The saved launch records include --async-scheduling on every process. Later checks recognize both spellings.',
        instrumentation='Diagnostic-only read-only mount of a process-local two-forward cap over the baked raon_deep.py. No serving algorithm or image changes. No deep capture on monitor. preflight.py records the exact transformation; verified-assets.json identifies the before/after digests.',
        archive_logs=logs,truncation='Original randomprof-timeline.json ends at one client’s first visible token; random-021 has 193 displayed steps versus 225 SQLite joined steps. REST timeline caps are bypassed. Verified all snapshot blobs against their stored activity counts.',
        clocks='Client and service share VM wall time. Monotonic/wall offset range is recorded per snapshot; ingress minus client send is checked per run. Kernel offsets use the device trace clock. No device-to-host offset is assumed.',
        portable_sha256={str(p.relative_to(D)):a.sha(p) for p in sorted(set(portable))},primary_sha256=fingerprint(primary))
    a.put(D/'manifest.json',manifest)
    sums=dict(manifest['portable_sha256'])
    sums['manifest.json']=a.sha(D/'manifest.json')
    (D/'SHA256SUMS').write_text(''.join(f'{digest}  {name}\n' for name,digest in sorted(sums.items())))
    env=(Path.home()/'raon-vllm/server.env').read_text().splitlines()
    secret=next(line.split('=',1)[1].strip().strip(chr(34)).strip(chr(39)).encode() for line in env if line.startswith('VLLM_API_KEY='))
    assert len(secret)>5
    assert all(secret not in (D/name).read_bytes() for name in sums), 'credential found in portable output'
    forbidden={'messages','text','logprobs','authorization','session','api_key','response_text'}
    def inspect_keys(obj):
        if isinstance(obj,dict):
            assert not forbidden.intersection(obj)
            for value in obj.values():inspect_keys(value)
        elif isinstance(obj,list):
            for value in obj:inspect_keys(value)
    for name in (D/'incidents.json',*D.glob('users-*.json')):
        inspect_keys(a.read(name))
    print(json.dumps(checked))
if __name__=='__main__':seal()
