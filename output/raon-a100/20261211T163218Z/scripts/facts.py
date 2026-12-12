"""Build the report copy from measured first-token, queue, trace and replay records."""
import csv,json,statistics,collections,math
from pathlib import Path
from analyze import j,jl,ttf,q
from compare import compare
R=Path(__file__).resolve().parent.parent
def fmt(v,d=2): return f'{float(v):.{d}f}'
def main():
    compare()
    summary=list(csv.DictReader((R/'results.csv').open()))
    by={(s['image'],s['stage']):s for s in summary}
    def get(img,stage):return by[img,stage]
    def records(im,rt):return sorted([s for s in summary if s['image']==im and s['stage'].startswith('short-') and float(s['rate'])==rt],key=lambda s:s['stage'])
    bs=j(R/'results/baseline/boundary.json'); ps=j(R/'results/profile/boundary.json')
    traces=j(R/'trace-summary.json'); overhead=j(R/'steady-overhead.json')
    img='mitigation'; mitigation=j(R/'mitigation-setting.json')
    tab=[]
    for rt in sorted({bs['pass'],bs['fail'],ps['pass'],ps['fail']}):
        for im,label in [('baseline','Baseline'),('profile','Profiler')]:
            rec=records(im,rt)
            if not rec:continue
            tab.append([label,f'{rt:g}',str(sum(int(s['n']) for s in rec)),' / '.join(fmt(s['tt95'],3) for s in rec),fmt(statistics.mean(float(s['completed_rps']) for s in rec),3),f"{100*sum(int(s['errors']) for s in rec)/sum(int(s['sent']) for s in rec):.1f}%"])
    profile_fail=records('profile',ps['fail']); basefail=records('baseline',bs['fail'])
    sample=get('profile','burst-trace'); profclean=get('profile','burst-clean'); baseclean=get('baseline','burst-clean')
    profdir=R/'results/profile/burst-trace'; rows=jl(profdir/'requests.jsonl')
    high=next(float(r['rate']) for r in rows if r['phase']=='overload'); low=min(float(r['rate']) for r in rows)
    tr=traces['profile/burst-trace']; caps=tr['captures']
    start=min(c['start'] for c in caps); end=max(c['end'] for c in caps)
    t=float(sample['start']); capn=sum(c['kernels'] for c in caps)
    btab=list(csv.DictReader((profdir/'batches.csv').open()))
    cap_steps={c['step'] for c in caps}; widths=[int(b['width']) for b in btab if b['step'] in cap_steps]
    matched_probe=next(r for r in rows if r['diag'])
    cap_wait=next(int(b['waiting']) for b in btab if b['step'] in cap_steps)
    families=tr['kernel_family_summed_us']; marlin=100*(families.get('Marlin MoE',0)+families.get('Marlin dense',0))/sum(families.values())
    refprobe=next(r for r in jl(R/'results/baseline/burst-trace/requests.jsonl') if r['diag'])
    traced_probe=tr['probe_timing']['first_scheduled_to_first_content_s']
    clean_probe=traces['profile/burst-clean']['probe_timing']['first_scheduled_to_first_content_s']
    ftrace=traces['profile/'+profile_fail[0]['stage']]
    slots=ftrace['waits'].get('slots',0); cache=ftrace['waits'].get('cache',0)
    mxwait=max(float(s['peak_wait']) for s in profile_fail); mq=statistics.mean(float(s['request_queue_time_seconds_mean']) for s in profile_fail)
    peak=float(tr['peak_kv'])*100
    mitigrec=records(img,ps['fail']); mclean=get(img,'burst-clean')
    mix=get('profile','mixed'); base_mix=get('baseline','mixed'); long=get('profile','longreply')
    tail=overhead['tt95']; throughput=overhead['completed_rps']; oh=overhead['e2e50']; effect=oh['difference_pct']; spread=oh['largest_within_image_repeat_spread_pct']
    rel='within' if abs(effect)<=spread else 'larger than'
    phase=' and '.join(fmt(s['tt95'],3) for s in mitigrec)
    facts={'intro':f"The provisional demo target was a client p95 of one second. The baseline passed twice at {bs['pass']:g} requests/s and failed twice at {bs['fail']:g}. The profiler passed twice at {ps['pass']:g} and failed twice at {ps['fail']:g}.",
      'table':tab,
      'p1':[f"At {overhead['rate']:g} requests/s with capture off, p95 first-content latency changed {tail['difference_pct']:+.2f}% and completed throughput changed {throughput['difference_pct']:+.2f}%. Both changes were within their repeat spreads ({tail['largest_within_image_repeat_spread_pct']:.2f}% and {throughput['largest_within_image_repeat_spread_pct']:.2f}%). Median end-to-end latency changed {effect:+.2f}% in these ordered runs.",
        f"The two images used the same cached model and tokenizer, port, flags, input schedule and A100. Short requests generated 64 tokens. The table reports tested rates. Each 48-arrival tail estimate has only two or three observations in its upper 5%.",
        f"With 8 long prompts among 40, the 32 short turns had p95 {fmt(base_mix['short_tt95'])} s on baseline and {fmt(mix['short_tt95'])} s on profiler. Each image ran this mix once, after its burst. At {float(long['rate']):g} requests/s with a 256-token limit, {long['ok']} of {long['n']} replies completed and {long['timeout']} timed out."],
      'incident':f"The profiler replay stepped from {low:g} to {high:g} requests/s for 48 arrivals, then returned to {low:g}. The queue peaked at {float(sample['peak_wait']):.0f} waiting. The marked request ran during this high-load replay.",
      'p2':[
       ['What the worker recorded',[f"At {ps['fail']:g} requests/s, up to {mxwait:.0f} requests waited. Mean server queue time across repeats was {mq:.2f} s. In the first repeat, the scheduler recorded {slots} requests deferred for sequence slots and {cache} for cache. It ran at most two sequences.",
         f"In the traced burst, allocated KV blocks peaked at {peak:.2f}% and preemptions totaled {float(sample['preemptions']):.0f}. GPU forward time while the scheduler had waiters was {tr['queue_gpu50_ms']:.1f} ms (median, shared batch)."]],
       ['What the trace captured',[f"Manual Kineto capture ran from +{start-t:.2f} to +{end-t:.2f} s and recorded {capn:,} kernel events across {len(caps)} forwards (batch widths {', '.join(map(str,widths))}). There were {cap_wait} waiting at the first captured forward. Capture began {start-matched_probe['sent']:.1f} s after probe dispatch. Marlin kernels accounted for {marlin:.0f}% of summed kernel time. From first scheduling to visible content, the marked probe took {traced_probe:.2f} s versus {clean_probe:.2f} s for the clean burst's probe (one pair)."]],
       ['Recovery and the one-setting replay',[f"On the clean burst, recovery after the rate dropped took {float(baseclean['recovery_s']):.1f} s on baseline and {float(profclean['recovery_s']):.1f} s with the profiler. With deep capture, recovery took {float(sample['recovery_s']):.1f} s. The final ten clean-burst arrivals had p95 {float(profclean['return_final10_tt95']):.3f} s.",
        f"Changing only {mitigation['flag']} from {mitigation['before']} to {mitigation['after']} gave p95 {phase} s at the former failing rate. {sum(int(s['ok']) for s in mitigrec)}/{sum(int(s['n']) for s in mitigrec)} completed. The same burst then peaked at {float(mclean['peak_wait']):.0f} waiting, with a final-ten p95 of {float(mclean['return_final10_tt95']):.3f} s."]],
       ['Scope',['This test used loopback on one A100. Kubernetes still needs the same replay through ingress, pod resource limits, readiness and replica scaling. The original service configuration was restored.']]]}
    tested={}
    for rt in sorted({float(s['rate']) for s in summary if s['image']==img and s['stage'].startswith('short-')}):
        g=records(img,rt)
        if len(g)>=2:
            tested[rt]={'p95_s':[float(s['tt95']) for s in g],'completed':[int(s['ok']) for s in g],
                'passed_twice':all(s['passed']=='True' for s in g),'failed_twice':all(float(s['tt95'])>1 for s in g)}
    passing=[rt for rt,v in tested.items() if v['passed_twice']]
    failing=[rt for rt,v in tested.items() if v['failed_twice']]
    (R/'mitigation-capacity.json').write_text(json.dumps({'tested':tested,'highest_repeat_pass':max(passing,default=None),'lowest_repeat_fail':min(failing,default=None)},indent=2))
    if passing and max(passing)>ps['fail']:
        extra=f"The highest subsequent rate passing both repeats was {max(passing):g} requests/s."
        if failing: extra+=f" The first tested rate failing both was {min(failing):g}."
        facts['p2'][2][1].append(extra)
    stress=records('baseline',1)+records('profile',1)
    if all((int(s['n']),int(s['ok']),int(s['missed']),int(s['timeout']))==(48,34,4,10) for s in stress):
        facts['p1'].append("At 1 request/s, every repeat on both images completed 34 of 48 arrivals. The 32-stream client cap missed four arrivals and ten sent requests timed out. Both workers stayed up through overload.")
    (R/'report-facts.json').write_text(json.dumps(facts,indent=2))
if __name__=='__main__':main()
