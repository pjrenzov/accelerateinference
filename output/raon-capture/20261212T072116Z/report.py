"""Write the review and budgets using only the measured, isolated stock runs."""
from collections import Counter
from datetime import datetime
from pathlib import Path
import json
import statistics
import audit as a

D=a.D
P=D/'private'
def phase_times():
    phases={}
    for line in (P/'phases.log').read_text().splitlines():
        ts,label=line.split(' ',1)
        phases[label]=datetime.fromisoformat(ts.replace('Z','+00:00')).timestamp()
    return phases

def budget(case,phases):
    width=case['case'].split('-')[1]
    label='diag'+width
    run=case['runs'][-1]
    folder=a.R/run['source']
    stages=a.history(folder.parent)
    gate=a.read(folder/'summary.json')['start']
    end=a.read(folder/'summary.json')['end']
    ready=phases['ready '+label]
    startup=ready-phases['start '+label]
    conditioning=gate-ready
    # Unmarked observed burst and drain durations for prospective timing.
    clean=next(r for r in reversed(case['runs'][:-1]) if r['input_signature']==run['input_signature'])
    replay=clean['run_duration_ms']/1000
    drain=max(0,clean['last_sample_minus_terminal_ms']/1000)
    teardown=max(0,phases['stop '+label]-end-max(0,run['last_sample_minus_terminal_ms'])/1000)
    # Two arms, three independent process/cold-cache repeats each.
    seconds=6*(startup+conditioning+replay+drain+teardown)
    return dict(control_and_candidate_arms=2,repetitions_per_arm=3,seconds_per_launch=dict(startup=startup,conditioning_and_warmup=conditioning,
                  unmarked_burst=replay,drain_to_last_scrape=drain,teardown=teardown),
                calculation='2 arms × 3 fresh starts × (startup + conditioning/warm-up + unmarked burst + drain + teardown)',
                gpu_minutes=round(seconds/60,2),gpu_hours=round(seconds/3600,4),cost_formula='GPU-hours × applicable hourly rate',
                sources=[label+' start/ready/stop in phases.log',run['id'],clean['id']],
                assumptions='One A100, same compiler-cache seed and conditioning sequence. Estimate excludes human review, queueing, model re-download and production-service restoration. No verified billing rate.')

def make():
    phases=phase_times()
    billed_window=(phases['restore']-phases['reserve'])/60
    verified=datetime.fromisoformat(a.read(D/'restoration.json')['utc'].replace('Z','+00:00')).timestamp()
    verified_window=(verified-phases['reserve'])/60
    runtime=sum((phases['stop '+l]-phases['start '+l])/60 for l in ('monitor','diag97','diag193','diag124','diag256'))
    proposals=[]
    rows=[]
    questions={
        '124':('Long prompts admitted early can consume many shared prefill steps while other admitted clients wait until cancellation.',
               'Compare a bounded, age-aware short-prefill admission order with the archived stock ordering. Keep arrivals, prompts, deadlines and offered work fixed.',
               'Increase completions by the 60 s deadline; report all-arrival first-content censoring and the longest-input quartile separately.'),
        '256':('The queue spans multiple prefill waves; a larger per-step token budget could reduce the number of waves while increasing each shared forward duration.',
               'Compare one larger prefill token budget of 8192 against the stock 4096. Hold all other serving flags fixed.',
               'Reduce all-arrival burst p95 toward 1000 ms with 256/256 completions.'),
        '97':('At 256 tokens per input, sequential prefill admissions can dominate the last requests even before KV occupancy peaks.',
              'Compare a single alternative 8192-token batch budget against the 4096-token control using the same three fixed width-97 tags.',
              'Reduce median of the three unmarked burst p95 values toward 1000 ms with every request completing.'),
        '193':('The clean profiler reported cache deferrals while the preemption counter stayed flat. Allocation can delay some admissions without evicting a running request. The contribution to total tail latency remains unmeasured.',
               'Add one monitoring-only per-deferred-request record of allocator free/required blocks and remaining scheduler token budget; compare with identical stock monitoring.',
               'Explain the first delayed admission for each selected late request and bound any profiler overhead against the stock control.')
    }
    for entry in a.read(D/'incidents.json')['cases']:
        case=a.read(D/entry['href']);width=case['case'].split('-')[1]
        anchor=next(r for r in case['runs'] if r['id']==case['original_anchor'])
        diag=case['runs'][-1]
        observation=anchor['native_summary']
        r=diag['selected']
        b=next(x for x in diag['L3']['batches'] if x['step']==r['step'])
        evidence=dict(file=entry['href'],original=anchor['id'],diagnostic=diag['id'],request_index=r['request_index'],step=r['step'],
                      selected_member_event=r['member_event_id'],scheduler_event=b['event'],cuda_event=b['cuda_event'],capture_event=r['capture_event_id'])
        deferrals=[]
        for monitored in case['runs']:
            if monitored['role'] in ('monitoring','archived_monitoring','original') and monitored['L3']:
                for request in monitored['requests']:
                    for kind,event,at,detail in request['events']:
                        if kind=='wait':
                            deferrals.append(dict(run=monitored['id'],event=event,request_index=request['index'],reason=detail['reason']))
        evidence['monitoring_deferrals']=deferrals
        control='Replay identical stock inputs and order at the original deadline with matching prefix hits and preconditioning. For widths, retain all three original tags.'
        hypothesis,change,metric=questions[width]
        proposals.append(dict(case=case['case'],status='pending_approval',executed=False,
            observation=dict(original_completed=anchor['L1']['completed'],original_users=len(anchor['requests']),original_visible=anchor['L1']['visible'],
                    original_median_completed_burst_p95_ms=case['original_completed_median_burst_p95_ms'],native_peak_waiting=observation['peak_wait'],
                    native_peak_kv_fraction=observation['peak_kv'],native_preemptions=observation['preemptions'],diagnostic_prefill_scheduled_ms=b['scheduled_ms'],
                    monitoring_deferral_reason_counts=dict(Counter(e['reason'] for e in deferrals)),diagnostic_queue_at_schedule=b['waiting'],diagnostic_batch_tokens=b['tokens']),
            evidence=evidence,hypothesis=hypothesis,uncertainty='One deep replay covers at most two shared forwards. Native samples can miss instantaneous pressure. Association cannot establish causality.',
            proposed_change=change,control=control,success_metric=metric,
            regression_checks=['Completions, missing first content, preemptions and KV allocation failures','Per-length fairness, output token counts and fixed prompt/response quality','Decode inter-token time and end-to-end latency on the paired stock workload'],
            stop_condition='Stop on OOM, new timeouts, changed token counts or quality, other GPU traffic, failure to drain, or a material latency regression in a control. End after the fixed three pairs.',
            budget=budget(case,phases)))
        monitored=[x for x in case['runs'] if x['role']=='monitoring']
        l3=', '.join(f"{x['id'].split('/')[-2]} {sum(y.get('scheduled',False) for y in x['requests'])}/{len(x['requests'])}" for x in case['runs'] if x['L3'] and x['role']!='diagnostic')
        note=f"{anchor['L1']['completed']}/{len(anchor['requests'])} completed"
        if width=='124':note+=f", {anchor['L1']['visible']} visible, all-arrival p95 ≥ {anchor['L1']['arrival_p95_floor_ms']/1000:.3f} s"
        else:note+=f", median burst p95 {case['original_completed_median_burst_p95_ms']/1000:.3f} s"
        if monitored:
            rep=case['representative_repeat']
            note+=f". Clean replay median {rep['monitoring_median_burst_p95_ms']/1000:.3f} s ({diag['stage']})"
        gaps='Unrelated intervening stages omitted. '+('Original endpoint has L3. ' if width=='256' else 'Original plain timing has no L3. ')
        rows.append(f"| [{width} users]({entry['href']}) | {anchor['id']} | {note} | peak waiting {observation['peak_wait']:.0f}, KV {observation['peak_kv']:.1%}, preemptions {observation['preemptions']:.0f} | {l3} | {len(diag['L4'])} joined captures, request {r['request_index']}, capture {r['capture_event_id']} | {gaps}Verified ordered prompt hashes and deadline. |")
    a.put(D/'proposals.json',proposals)
    inventory=a.read(D/'archive-audit.json')
    grid=['# Archive coverage by case, run, arm and stage','',
          'L1 counts use the original gate. L3 counts require request membership plus the matching shared CUDA event. L4 counts require a joined, decompressed device trace. A dash means this arm has no snapshot.','',
          '| Case | Run / arm / stage | L1 completed / visible / users | L2 scrapes | L3 scheduled / batches | L4 captures |',
          '|---|---|---:|---:|---:|---:|']
    for s in inventory['stages']:
        l3='—' if s['L3_batches'] is None else f"{s['L3_scheduled']} / {s['L3_batches']}"
        grid.append(f"| {s['case']} | {s['run']} | {s['completed']} / {s['visible']} / {s['n']} | {s['L2_samples']} | {l3} | {s['L4_verified']} |")
    grid.extend(['','## New stock captures and conditioning stages','',
                 '| Role | Run / process / stage | L1 completed / visible / users | L2 scrapes | L3 scheduled / batches | L4 captures |',
                 '|---|---|---:|---:|---:|---:|'])
    for s in a.read(D/'capture-stages.json'):
        grid.append(f"| {s['role']} | {s['run']} | {s['completed']} / {s['visible']} / {s['n']} | {s['L2_samples']} | {s['L3_scheduled']} / {s['L3_batches']} | {s['L4_verified']} |")
    (D/'stage-coverage.md').write_text('\n'.join(grid)+'\n')
    lines=['# Stock Raon evidence on one A100','',f"Archive commit `e0b2f3dcd98d673f7b90ebb6ea4f5eb74d2b884c`. Capture run `{D.name}`. The provisional target is one second from burst release to first non-whitespace content, with all arrivals completing.",'',
        '| Case | Original anchor | L1 | L2 at anchor | L3 scheduled requests by monitoring run | L4 diagnostic only | Fidelity and gaps |','|---|---|---|---|---|---|---|',*rows,'',
        'The 124-user stock standard, randomprof and edgebase bursts completed 15, 17 and 16 requests respectively. The 256-user diagnostic also recorded its own unmarked overload precondition. That run has a separate ID and counts. A timeout with no observed membership has queue evidence only. Each case file provides a separate timeline for each burst, its ordered conditioning history, sample intervals, censorship counts and database-local event IDs. In the three 193-user monitoring bursts, the scheduler recorded 3, 3 and 2 cache deferrals and zero native preemptions. Kernel time is shared batch work.','',
        'Plain stock and instrumented workers can reserve different KV capacities at the same 0.78 utilization setting. The initial native cache configuration in every run records the actual capacity. The 124-user lower bound uses client-observed timeout times, including timer rounding beyond the configured 60 seconds.','',
        'The width controls reproduced three distinct prompt sets in monitoring mode. Each diagnostic used the monitoring repetition nearest the median failing burst p95. The 124-user marker used index 1, which entered a prefill several seconds after release in edgebase. Index 220 entered a late prefill wave in the 256-user archive. The absolute clock and unfiltered source records are in private evidence.','',
        '## Archived controls','',
        'The [archive coverage table](stage-coverage.md) and [machine-readable inventory](archive-audit.json) include recovery probes and earlier modified arms, with a separate row per arm and stage. The [ten-user audit](ten-user-audit.json) checks ordered hashes, output limits, deadlines and ordered batch composition. S kernel-capture has related deep traces. The exact earlier modified random-028 trace is unavailable. T confirm uses a different intervention and deadline.','',
        '## Capture and restoration','',
        f"The experimental containers occupied {runtime:.2f} A100-minutes measured from launch to post-snapshot removal. The service reservation was {billed_window:.2f} minutes through systemd restart and {verified_window:.2f} minutes through the authenticated stream check. These are elapsed times on the existing VM. [Phase timestamps](phases.log) and the [authenticated restoration check](restoration.json) record the boundaries.",'',
        '[Incident index](incidents.json) · [Pending proposals and budgets](proposals.json) · [Manifest and checksums](manifest.json) · [Validation](validation.json) · [Checksums](SHA256SUMS)']
    lines.extend(['','## Verified diagnostic paths',''])
    for entry in a.read(D/'incidents.json')['cases']:
        case=a.read(D/entry['href'])
        d=case['runs'][-1]
        pick=d['selected']
        cap=next(c for c in d['L4'] if c['event_id']==pick['capture_event_id'])
        native=d['L2'][pick['native_sample_index']]
        lines.append(f"\n- **{case['case']}**. Request {pick['request_index']} in {d['stage']} was scheduled at {pick['batch_scheduled_ms']:.1f} ms. Nearest native scrape {native['ms']:.1f} ms, {native.get('num_requests_waiting','unknown')} waiting. Member {pick['member_event_id']} → batch {pick['stage_event_id']} → CUDA {pick['cuda_event_id']} → capture {cap['event_id']} with {len(cap['kernels'])} device kernels. All IDs in this chain belong to {d['id']}.")
    lines.extend(['','## Rechecking the bundle','',
                  'Run `python3 -B validate.py --archive` here to check the portable files and archived Git objects. Run `python3 -B validate.py --raw` in the same folder on the VM to reopen all primary files and recheck their SHA-256 digests.',
                  '',f'The private VM evidence root is `~/raon-captures/{D.name}/`. The manifest lists paths relative to that root.'])
    (D/'coverage.md').write_text('\n'.join(lines)+'\n')
    return dict(experiment_container_minutes=runtime,original_service_reservation_minutes=billed_window,reservation_to_verified_stream_minutes=verified_window)
if __name__=='__main__':print(make())
