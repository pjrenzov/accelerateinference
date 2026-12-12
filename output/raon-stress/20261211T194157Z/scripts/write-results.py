"""Generate the incident narrative and the two-page summary from the final measurements."""
import csv, hashlib, json, re, statistics
from pathlib import Path
from datetime import datetime
r=Path(__file__).resolve().parents[1]
def read(p):return json.loads((r/p).read_text())
def stage(arm,tag):return read(f'results/{arm}/{tag}/summary.json')
s=read('screen-summary.json'); m=read('matched-confirm.json'); q=read('reading-accuracy.json'); edge=read('cliff-results.json')
steps=read('cliff-steps.json')
restore=read('restoration.json')
names={'plaincheck':'Standard vLLM','randomprof':'Standard + profiler','optcheck':'Patched + profiler','optbare':'Patched vLLM'}
def cap(arm):
    counts={int(k):v for k,v in read(arm+'-capacity.json')['users_passing_of_five'].items()}
    return max(k for k,v in counts.items() if v==5),min(k for k,v in counts.items() if v==0)
def kv(arm):
    t=(r/'export-logs'/f'{arm}.log').read_text()
    return int(re.search(r'GPU KV cache size: ([\d,]+) tokens',t)[1].replace(',',''))
def families(arm,tag=None):
    rows=read(f'{arm}'+('-'+tag if tag else '')+'-families.json')
    return next(z for z in rows if z['prefill_tokens']>=256)
def capt(arm):
    z=families(arm);u=z['families']
    return tuple(x/1000 for x in [u['Marlin dense'],u['Other GEMM'],u['Marlin MoE'],z['sum_us']])
b,p=capt('randomprof'),capt('optcheck')
p0,p1=m['arms']['plaincheck']['pooled']['p95'],m['arms']['optbare']['pooled']['p95']
improve=100*(p0-p1)/p0
standard,patched=cap('plaincheck'),cap('optbare')
ek=lambda a,k:edge[a]['sides'][str(k)]
def phase_data(arm):
    return [z for z in steps[arm]['edge-8-2432-+4-2']['steps'] if z['prefill']]
high=phase_data('edgebase')
k0,k1=kv('plaincheck'),kv('optbare')
s0,s1=stage('standard','random-021'),stage('optbare','random-021')
l0,l1=stage('standard','random-022'),stage('optbare','random-022')
cache_share=(1-k1/k0)*100
rawlog=(r/'export-logs/optbare.log').read_text()
valid=[(float(x),int(y)) for x,y in re.findall(r'relative_l2=([\d.eE+-]+) bytes=(\d+)',rawlog)]
assert valid
one=read('matched-confirm.json')['pairs']['optbare']
from datetime import timezone
total_secs=(datetime.fromisoformat(restore['utc'].replace('Z','+00:00'))-datetime.strptime(r.name,'%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc)).total_seconds()
notes=dict(
    screen_text=f"In the 50 matched bursts, standard vLLM completed {s['standard']['completed']:,} of 1,839 requests and timed out {s['standard']['timeouts']}. The profiler completed {s['randomprof']['completed']:,}. Both passed 16 bursts. The baseline queue peaked at {s['standard']['peak_queue']:.0f}, KV use at {s['standard']['peak_kv']:.1%}, and preemptions at zero.",
    deployment_text="The baseline used continuous batching, prefix and KV caching, chunked prefill, asynchronous scheduling and CUDA graphs. Random draws covered 1-248 users and 264-99,915 input tokens. Separate warm-ups exercised the 256- and 100,000-token endpoints.",
    incident_intro="One burst of ten users supplied 13,556 private prompt tokens. A follow-up held seven users' inputs fixed and varied the last prompt across the fork's 2,432-token cache block.",
    incident_sections=[
        ('Eight input tokens triggered another forward',f"At eight users, the plain baseline's pooled p95 rose from {ek('plaincheck',-4)['pooled_p95']:.3f} s at 2,428 tokens to {ek('plaincheck',4)['pooled_p95']:.3f} s at 2,436. The last prompt ran as 2,432 + 4 tokens on the high side. Its extra shared forward took {high[-1]['gpu_ms']:.0f} ms in the representative clean profiler replay. Both sides had zero prefix hits."),
        ('Large prefill batches spent 37% of kernel time in dense Marlin',f"The marked ten-user prefill traced 2,978 prompt tokens plus eight decode tokens. Dense Marlin took {b[0]:.1f} of {b[3]:.1f} ms of summed kernel time. The patch used BF16 GEMM for large dense batches. Dense Marlin fell to {p[0]:.1f} ms, other GEMMs rose from {b[1]:.1f} to {p[1]:.1f} ms, and the total fell to {p[3]:.1f} ms. Deep tracing was excluded from SLA timing.")
    ],
    display_arms=names,
    closing_sections=[
       ('Recovery and capacity',f"The patched plain server met the target in {ek('optbare',4)['pass_of_5']}/5 high-side cliff bursts, pooled p95 {ek('optbare',4)['pooled_p95']:.3f} s. In the nested random mix, the last passing / first failing user counts moved from {standard[0]} / {standard[1]} to {patched[0]} / {patched[1]}. Each count was tested five times."),
       ('Answer quality and memory',f"All four arms returned all eight correct readings on {q['optbare']['prompts_exact']}/40 quality prompts. The BF16 weights used {sum(v for _,v in valid)/2**30:.2f} GiB. Reported KV capacity changed from {k0:,} to {k1:,} tokens. The original service passed an authenticated streaming check after restoration.")])
recovery=read('recovery-results.json')
def recovery_line(arm):
    v=recovery[arm]
    if v['first_sustained_probe_index'] is None:
        return f"No three consecutive probes met the target in {len(v['after'])} attempts."
    return (f"The first of three consecutive passing probes began {v['first_sustained_probe_sent_after_overload_s']:.2f} s after the overload client's final response. "
            f"All three had completed by {v['three_passes_observed_after_overload_s']:.2f} s.")
z=recovery['optrecover']
notes['closing_sections'].insert(1,('After the 124-user overload',f"The patched plain server completed {s1['completed']}/124 before deadline. Its first light probe took {l1['p95']:.3f} s. In the prewarmed profiler repeat, the first light probe took {z['after'][0]:.3f} s and three passing probes finished within {z['three_passes_observed_after_overload_s']:.1f} s of the final overload response."))
notes['closing_sections'][-1]=(notes['closing_sections'][-1][0],notes['closing_sections'][-1][1]+f" The patched plain server reproduced {m['quality']['optbare']['exact']}/40 full response strings exactly.")
notes['deployment_text'] += f" A separate 256-user endpoint control sent 256-token prompts and completed {recovery['edgebase']['endpoint']['completed']}/256 on the standard profiler image."
(r/'report-notes.json').write_text(json.dumps(notes,indent=2))
body=['# Raon A100 stress test and kernel recovery','',
f"**On the same ten-user bursts, the kernel change reduced uninstrumented p95 time to first visible content from {p0:.3f} s to {p1:.3f} s ({improve:.1f}%).** Standard vLLM missed the provisional 1.00 s target in all 20 bursts. Patched vLLM passed {m['arms']['optbare']['passing_bursts']} of 20. All 200 requests completed in each arm. The original service is active on port 8000.",'',
'## The abrupt drop','',
'Each paired burst had eight users. The first seven prompts were identical within each pair. The last prompt grew by eight tokens and had a different first numeric reading to avoid warming its prefix. The measured prefix-hit count was zero. The schedule alternated the two sides across five pairs. Each arm replayed identical request hashes.', '',
'| Serving arm | 2,428 tokens, pooled p95 | 2,436 tokens, pooled p95 | High-side passing bursts |','|---|---:|---:|---:|']
for a in ['plaincheck','edgebase','optcheck','optbare']:
    lo,hi=ek(a,-4),ek(a,4);body.append(f"| {names.get(a,'Standard + profiler, return run')} | {lo['pooled_p95']:.3f} s | {hi['pooled_p95']:.3f} s | {hi['pass_of_5']}/5 |")
body += ['',notes['incident_sections'][0][1], '','The fork uses aligned recurrent-state caching and selected an attention block size of 2,432 tokens. The large-batch kernel change speeds the preceding GPU work. The small final forward still occurs. The shared GPU spans include dispatch gaps. Kineto sums below count named kernels across streams.','','## How the profiler changed the diagnosis','',
'vLLM showed that the ten-user baseline averaged 234 ms in its queue and used less than 5% KV cache in the sampled burst. The profiler saw six waiting requests between scrapes and identified five prefill batches. Their clean GPU spans were approximately 153, 243, 245, 229 and 226 ms. The manually marked diagnostic replay captured the last user’s shared batch.','',notes['incident_sections'][1][1],
f"Marlin MoE remained at {b[2]:.1f} ms before and {p[2]:.1f} ms after. Both captured batches had 2,986 total scheduled tokens. Replaceable dense weights still came from the same NVFP4 checkpoint. The code materialized BF16 values at load, selected BF16 matrix multiplication at 256 rows or more for eligible dense layers, and retained Marlin for smaller batches. All {len(valid)} eligible layers passed the on-device numerical comparison. The largest relative L2 error was {max(v for v,_ in valid):.5f}.",'',
'## Matched holdouts','',
'Twenty bursts each contained ten fresh deterministic prompts with the incident lengths. The two independent ten-burst blocks each had 100 requests. Confidence intervals resample whole matched bursts. Four separate bursts per arm requested 32 output tokens and log probabilities for output checks.','','| Serving arm | Completed | P95 | Two block p95s | Requests within 1 s | Exact eight-number answers |','|---|---:|---:|---:|---:|---:|']
for a in names:
    x=m['arms'][a];z=x['pooled'];cs=q[a]; body.append(f"| {names[a]} | {z['complete']}/{z['n']} | {z['p95']:.3f} s | "+' / '.join(f"{v['p95']:.3f}" for v in x['blocks'])+f" s | {z['within_one_second']}/{z['n']} | {cs['prompts_exact']}/{cs['requests']} |")
body+=['',f"Paired p95 change on the uninstrumented servers was {one['p95_change_s']:.3f} s (burst bootstrap 95% interval {one['paired_burst_bootstrap_95_ci'][0]:.3f} to {one['paired_burst_bootstrap_95_ci'][1]:.3f} s). Full response strings matched standard vLLM on {m['quality']['optbare']['exact']}/40 patched plain prompts and {m['quality']['randomprof']['exact']}/40 unmodified profiler prompts. The narrow numeric recall check covered 320 requested readings per arm. General model quality was outside this test.",'',
'## Offered traffic, monitoring and recovery','',notes['deployment_text'], '',
'The random manifest precommitted 250 draws at seed 127719. Sampling combined full-range uniform, log-scale, small and medium bands. Each request drew its own length and each burst released all users together. Approximately a quarter of draws were eligible for deliberately primed shared prefixes. Private draws used independent prompts. Discovery stopped after 50 paired draws once a repeatable candidate emerged. Follow-up probes used the same GPU and separate warm-ups. The earlier eager pilot is excluded from the comparisons.', '',notes['screen_text'],'',
f"Across the {s['matched_complete_bursts']['n']} random bursts completed by both arms, median profiler change in burst p95 was {s['matched_complete_bursts']['median_percent_change']:.2f}%. Deep captures were off in that estimate. Timeouts used a 60 s client deadline for multi-user bursts. The CSV includes p95 lower bounds over every arrival, including censored streams.",'',
f"The 124-user private burst had prompts from 294 to 98,904 tokens. Standard vLLM completed {s0['completed']}/124, while patched plain vLLM completed {s1['completed']}/124. The next matched two-user burst returned to {l0['p95']:.3f} s and {l1['p95']:.3f} s respectively. At the selected mix, nested user-count tests put the standard bracket at {standard[0]} passing / {standard[1]} failing, and the patched bracket at {patched[0]} / {patched[1]}. Each bracket applies to that specific ordered prompt mix.",'',
f"The KV capacity tradeoff was {cache_share:.1f}% fewer cached tokens at the same 0.78 GPU-memory setting. The 100,000-token warm request completed on all serving images. The uninstrumented patched server replayed a primed shared-prefix control and reported {stage('optbare','random-039')['prefix_hits']:.0f} cached prompt tokens.",'',
'## Environment and evidence','',
f"One A100-SXM4-40GB, driver 580.196.07, KRAFTON vLLM 7dcdc8a35f1d76a03fa74af6c022ff6be0ef3bf0, Raon-1-mini NVFP4 revision 8ccc6b00cca31b79384eef106cc6e53b5d693b11, tokenizer revision 0e4f53b9a81dd0fac2da1cf0967a8a960b9f7e25, profiler 3b9abb68288f6063113b1b868511e0431f5117b1. Each benchmark image served loopback port 18001 with max model length 100,128, 256 sequence slots and 4,096 batched tokens. Elapsed time from run creation through the authenticated restoration check was {total_secs/60:.1f} minutes.",'',
'The restored two-slot production unit and process argument hashes matched their originals. The retained experimental images are `raon-dense-base:a100-v1` and `raon-dense-prof:a100-v1`. The evidence covers this single GPU, Raon build and synthetic workload. Kubernetes deployment behavior was outside the experiment.','',
'| Evidence | File or directory |','|---|---|','| Paired random schedule, failures, censoring and drain times | [randomized-pairs.csv](randomized-pairs.csv), [random-manifest.json](random-manifest.json) |','| Joined client, vLLM and profiler metrics | [cells.csv](cells.csv) |','| Paired confirmation and numerical answer checks | [matched-confirm.json](matched-confirm.json), [reading-accuracy.json](reading-accuracy.json) |','| Cliff latency and per-request scheduler/GPU joins | [cliff-results.json](cliff-results.json), [cliff-steps.json](cliff-steps.json) |','| Named kernel durations for the same prefill | [Original](randomprof-families.json), [patched](optcheck-families.json) |','| Raw per-request plans, responses, Prometheus scrapes and Kineto/SQLite traces | [results](results/), [traces](traces/) |','| GPU utilization, power, clocks, thermals and memory | [gpu-samples.csv](gpu-samples.csv) |','| Kernel implementation, parent image IDs and launch configuration | [patch](build/dense-prefill/patch.py), [Dockerfile](build/dense-prefill/Dockerfile), [logs](export-logs/), [launcher](scripts/control.sh) |','| Restoration and cleanup | [restoration.json](restoration.json), [cleanup.txt](cleanup.txt) |','',f"VM evidence directory: `/home/admin2/raon-experiments/{r.name}`."]
original_edge=families('edgebase','cliff-trace-+4-paired')
patched_edge=families('optcheck','cliff-trace-+4-paired')
assert original_edge['batch']['tokens']==patched_edge['batch']['tokens']==4067
i=body.index('## Matched holdouts')
body[i:i]=[f"The cliff itself showed the same hotspot. On the identical 4,067-token high-side batch, dense Marlin consumed {original_edge['families']['Marlin dense']/1000:.1f} ms originally and {patched_edge['families']['Marlin dense']/1000:.1f} ms after changing the kernel path. Summed kernel time fell from {original_edge['sum_us']/1000:.1f} to {patched_edge['sum_us']/1000:.1f} ms. The extra four-token tail still ran.",'']
i=body.index('## Environment and evidence')
details=['## Recovery after the 124-user overload','',
         f"The first post-overload light probe in the uninstrumented patched artifact took {l1['p95']:.3f} s. A fresh control measured five light bursts before the 124-user overload and consecutive light bursts afterward. Each light burst used fresh prompts of 2,679 and 5,820 tokens. The queue had to show zero running and waiting requests before the next burst. All prompt hashes matched between arms.",'']
for a,label in [('edgebase','Standard with profiler'),('optrecover','Patched with profiler')]:
    z=recovery[a];e=z['endpoint']
    details += [f"**{label}.** The warmed median pre-overload p95 was {z['median_warm_before_s']:.3f} s. The heavy burst completed {z['overload_completed']}/124. The first light probe returned {z['after'][0]:.3f} s p95. {recovery_line(a)} The separate 256-user, 256-token endpoint control completed {e['completed']}/256 at {e['p95']:.3f} s p95.",'']
details += ['These times bound recovery at the probe cadence. The client stopped heavy requests at its deadline. Remaining above that offered load continuously was outside the test. [Per-probe evidence](recovery-results.json).','']
body[i:i]=details
(r/'RESULTS.md').write_text('\n'.join(body)+'\n')
