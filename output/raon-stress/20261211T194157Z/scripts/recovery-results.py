from pathlib import Path
import json, statistics
root=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text())
out={};plans={}
for arm in ('edgebase','optrecover'):
    path=root/'results'/arm
    groups={}
    for pat in ('recovery-before-*','random-021','recovery-after-*','endpoint-256-by-256'):
        ss=[]
        for folder in sorted(path.glob(pat)):
            s=read(folder/'summary.json');plan=read(folder/'plan.json')
            tag=s['tag']
            if tag in plans:assert plans[tag]==plan,(arm,tag)
            plans[tag]=plan
            ss.append(s)
        assert ss,(arm,pat)
        groups[pat]=ss
    times=[s['p95'] for s in groups['recovery-before-*']]
    after=groups['recovery-after-*'];ol=groups['random-021'][0]
    streak=next((i for i in range(len(after)-2) if all(s['pass'] for s in after[i:i+3])),None)
    endpt=groups['endpoint-256-by-256'][0]
    out[arm]=dict(before=times,median_warm_before_s=statistics.median(times[-3:]),
                  overload_n=ol['users'],overload_completed=ol['completed'],overload_timeouts=ol['timeouts'],
                  peak_queue=ol['peak_wait'],preemptions=ol['preemptions'],after=[s['p95'] for s in after],
                  first_sustained_probe_index=streak,
                  first_sustained_probe_sent_after_overload_s=after[streak]['start']-ol['end'] if streak is not None else None,
                  three_passes_observed_after_overload_s=after[streak+2]['end']-ol['end'] if streak is not None else None,
                  endpoint=dict(n=endpt['users'],completed=endpt['completed'],p95=endpt['p95'],queue=endpt['peak_wait']))
(root/'recovery-results.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out))
