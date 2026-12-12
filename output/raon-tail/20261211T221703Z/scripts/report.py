"""Render the measured result, including the earlier resident-BF16 comparison."""
import json
import re
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from pathlib import Path

root = Path(__file__).resolve().parents[1]
def read(name):
    return json.loads((root / name).read_text())

def capacity(arm):
    log = (root / 'export-logs' / (arm + '.log')).read_text()
    return int(re.search(r'GPU KV cache size: ([\d,]+)', log)[1].replace(',', ''))

c = read('comparison.json')
native = read('native-metrics.json')
paired = read('paired-results.json')
quality = read('plain-quality.json')
guards = read('guard-results.json')
trace = read('trace-tail.json')
restore = read('restoration.json')
assert (root / 'selected-arm.txt').read_text().strip() == 'recurrent'
assert read('diagnosis/marlin-base.json') == read('diagnosis/marlin-final.json') == read('diagnosis/marlin-profiled.json')
assert restore['stream_completed'] and restore['running_experiment_containers'] == 0
a, b = [c[u]['groups']['above'] for u in ('stockplain','finalplain')]
assert a['n'] == b['n'] == 10 and b['passed'] == 10
names = {'reference':'Stock + profiler','graph':'All segmented graphs + profiler',
         'selective':'Selective graphs + profiler','recurrent':'Selective graphs and fused RDA + profiler',
         'stockplain':'Stock, plain','finalplain':'Final candidate, plain'}
stock_kv, final_kv = [capacity(u) for u in ('stockplain','finalplain')]
assert final_kv >= stock_kv
lines = ['# Fixing Raon’s four-token tail on the A100', '',
    f'The final uninstrumented image served the eight-user burst at **{b["p95"]:.3f} s p95**. The original packed-weight image took **{a["p95"]:.3f} s**. All ten candidate bursts met the one-second first-visible-content target and all 80 requests completed. Stock missed on all ten bursts. The median shared forward for the four-token continuation fell from **{c["reference"]["tail_median_ms"]:.1f} to {c["recurrent"]["tail_median_ms"]:.1f} ms**.',
    '',f'The earlier result came from dispatching large dense prefills to BF16 matrix multiplication using resident BF16 weight copies. The new result comes from segmented CUDA graph replay and a fused short recurrent delta-attention (RDA) kernel. vLLM allocated **{final_kv:,} KV tokens** in the final plain run and **{stock_kv:,}** in the plain stock run. The final and stock Marlin dispatch files and native libraries matched byte for byte. [Binary hashes](diagnosis/marlin-final.json)',
    '', '## Eight-user boundary', '',
    '| Serving arm | p95 at 2,428 | p95 at 2,436 | Passes at 2,436 | Four-token step, median | Allocated KV tokens |',
    '|---|---:|---:|---:|---:|---:|']
for arm, name in names.items():
    v = c[arm]
    lo, hi = v['groups']['below'], v['groups']['above']
    t = v['tail_median_ms']
    measured = f'{t:.1f} ms' if t is not None else '—'
    lines.append(f'| {name} | {lo["p95"]:.3f} s | {hi["p95"]:.3f} s | {hi["passed"]}/{hi["n"]} | {measured} | {capacity(arm):,} |')
p = paired['finalplain']
ns, nf = [native[u]['above'] for u in ('stockplain','finalplain')]
g = trace['recurrent']
lines += ['',f'The plain p95 gain was {(a["p95"]-b["p95"])*1000:.0f} ms ({100*(1-b["p95"]/a["p95"]):.1f}%). Individual paired burst p95 gains ranged from {p["paired_min_s"]*1000:.0f} to {p["paired_max_s"]*1000:.0f} ms. On the five archived seeds common to all three experiments, stock took {paired["plaincheck"]["pooled_first5_s"]:.3f} s, the resident-BF16 image took {paired["optbare"]["pooled_first5_s"]:.3f} s, and this packed-weight candidate took {p["pooled_first5_s"]:.3f} s. The earlier BF16 result had 26.8% fewer KV tokens available.',
    '', '## What the profiler found', '',
    'The 2,436-token prompt crossed Raon’s 2,432-token recurrent-state checkpoint. Its last four prompt tokens shared a new vLLM forward with seven decode tokens from the other users. The profiler linked the request to that 11-token batch and timed the forward with CUDA events. In the separate stock diagnostic trace, dense Marlin accounted for 3.2 ms of 32.9 ms of named kernel work. Long gaps separated GPU launches.',
    '', 'Selective graph replay reduced the clean forward to 45.3 ms. The fused RDA kernel then scanned each short sequence in registers and wrote its final state once. This replaced the multi-kernel chunk-prefill operation on this shape and reduced the clean forward to 29.5 ms. All four profiled arms kept the same checkpoint boundary and batch composition.',
    '', f'The stock diagnostic captured {trace["reference"]["activity_counts"]["kernel"]:,} kernels. The final diagnostic captured {g["activity_counts"]["kernel"]:,}, including {g["short_scan_kernels"]} short RDA kernel calls totaling {g["short_scan_total_ms"]:.2f} ms. Dense Marlin took {g["marlin_dense_ms"]:.1f} ms in the final diagnostic. Diagnostic tracing itself extends elapsed time. Reported serving improvements use the ten unmarked trials. [Kernel traces](trace-tail.json) · [Shared-step timings](comparison.json)',
    '', f'vLLM’s own one-second TTFT histogram bucket rose from {ns["server_within_1s"]:.0f}/80 requests to {nf["server_within_1s"]:.0f}/80. Mean server queue time moved from {ns["mean_queue_s"]*1000:.0f} to {nf["mean_queue_s"]*1000:.0f} ms. Mean prefill time moved from {ns["mean_prefill_s"]*1000:.0f} to {nf["mean_prefill_s"]*1000:.0f} ms. The above-boundary timing stages recorded {nf["prefix_hits"]:.0f} prefix-hit tokens and {nf["preemptions"]:.0f} preemptions. [Native counters](native-metrics.json)',
    '', '## Output quality and cache reuse', '']
qe = quality['quality-edge-']
e, ec = c['finalplain']['quality']['edge'], c['finalplain']['quality']['cache']
ck = guards['finalplain']['checkpoint']
lines += [f'The final plain image returned all eight requested readings on {e["exact"]}/{e["n"]} edge prompts and {ec["exact"]}/{ec["n"]} shared-prefix prompts. On paired edge prompts, {qe["exact_32_token_string"]}/{qe["requests"]} full 32-token greedy strings matched the plain control. Exact text through the first normal stop matched on {qe["exact_text_through_first_stop"]}/{qe["requests"]}. The harness deliberately forced 32 output tokens. These checks establish recall on this workload and quantify the observed textual differences.',
    '', f'Three additional 2,436-token prompts were each replayed verbatim. Cold requests had {[int(x["cold_hits"]) for x in ck]} prefix-hit tokens. Warm requests had {[int(x["warm_hits"]) for x in ck]}. Exact recall passed on {sum(x["recall_correct_cold"] for x in ck)}/3 cold and {sum(x["recall_correct_hit"] for x in ck)}/3 warm requests. The independent FP32 check covered fresh, initialized and mixed state. Maximum absolute output error was 3.81 × 10⁻⁶, maximum stored-state error was 1.19 × 10⁻⁷, and untouched slots matched exactly. [Numerical check](export-logs/short-validation.txt) · [Paired quality](plain-quality.json) · [Cache checks](guard-results.json)',
    '', '## Other serving loads', '',
    f'The separate ten-user mixed-prompt workload went from {c["stockplain"]["groups"]["ten"]["p95"]:.3f} s to {c["finalplain"]["groups"]["ten"]["p95"]:.3f} s p95. It met the target on {c["finalplain"]["groups"]["ten"]["passed"]}/5 candidate bursts. Three larger short-prompt bursts at each width checked the effect of using fewer CUDA graph buckets. The table gives median per-burst p95 and output rate.',
    '', '| Clients | Stock p95 | Final p95 | Stock output tokens/s | Final output tokens/s | Final completions | Final peak KV use |',
    '|---:|---:|---:|---:|---:|---:|---:|']
for width, new in guards['finalplain']['widths'].items():
    old = guards['stockplain']['widths'][width]
    lines.append(f'| {width} | {old["median_burst_p95_s"]:.3f} s | {new["median_burst_p95_s"]:.3f} s | {old["median_output_tps"]:.0f} | {new["median_output_tps"]:.0f} | {new["complete"]}/{new["requests"]} | {100*new["peak_kv_fraction"]:.1f}% |')
restored_local = datetime.strptime(restore['utc'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc).astimezone(ZoneInfo('Asia/Kolkata')).strftime('%H:%M:%S IST on %d %B %Y')
start = datetime.strptime(root.name, '%Y%m%dT%H%M%SZ')
end = datetime.strptime((root/'cleanup-utc.txt').read_text().strip(), '%Y-%m-%dT%H:%M:%SZ')
lines += ['',f'The monitored experiment lasted {(end-start).total_seconds()/60:.1f} minutes through cleanup. The original service completed an authenticated Raon stream on port 8000 at {restored_local}. The unit and process arguments matched their pre-experiment hashes. The optimized image is available as raon-tail-finalplain:probe1 on the experiment Docker store. [Restoration record](restoration.json)',
    '', '[Method and exact workload](METHOD.md) · [Source-checked kernel patch](build/short-rda/short-rda.patch) · [Graph change](build/selective/limit.py) · [Image IDs](image-ids.txt) · [Raw requests and Prometheus scrapes](results) · [Profiler databases](traces)']
(root/'RESULTS.md').write_text('\n'.join(lines)+'\n')
