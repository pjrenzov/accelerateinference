# Fixing Raon’s four-token tail on the A100

The final uninstrumented image served the eight-user burst at **0.940 s p95**. The original packed-weight image took **1.080 s**. All ten candidate bursts met the one-second first-visible-content target and all 80 requests completed. Stock missed on all ten bursts. The median shared forward for the four-token continuation fell from **137.5 to 29.5 ms**.

The earlier result came from dispatching large dense prefills to BF16 matrix multiplication using resident BF16 weight copies. The new result comes from segmented CUDA graph replay and a fused short recurrent delta-attention (RDA) kernel. vLLM allocated **1,408,050 KV tokens** in the final plain run and **1,397,620** in the plain stock run. The final and stock Marlin dispatch files and native libraries matched byte for byte. [Binary hashes](diagnosis/marlin-final.json)

## Eight-user boundary

| Serving arm | p95 at 2,428 | p95 at 2,436 | Passes at 2,436 | Four-token step, median | Allocated KV tokens |
|---|---:|---:|---:|---:|---:|
| Stock + profiler | 0.938 s | 1.081 s | 0/10 | 137.5 ms | 1,399,706 |
| All segmented graphs + profiler | 0.911 s | 0.961 s | 10/10 | 45.2 ms | 1,345,470 |
| Selective graphs + profiler | 0.912 s | 0.960 s | 10/10 | 45.3 ms | 1,408,050 |
| Selective graphs and fused RDA + profiler | 0.913 s | 0.943 s | 10/10 | 29.5 ms | 1,408,050 |
| Stock, plain | 0.937 s | 1.080 s | 0/10 | — | 1,397,620 |
| Final candidate, plain | 0.912 s | 0.940 s | 10/10 | — | 1,408,050 |

The plain p95 gain was 140 ms (13.0%). Individual paired burst p95 gains ranged from 134 to 162 ms. On the five archived seeds common to all three experiments, stock took 1.080 s, the resident-BF16 image took 0.913 s, and this packed-weight candidate took 0.941 s. The earlier BF16 result had 26.8% fewer KV tokens available.

## What the profiler found

The 2,436-token prompt crossed Raon’s 2,432-token recurrent-state checkpoint. Its last four prompt tokens shared a new vLLM forward with seven decode tokens from the other users. The profiler linked the request to that 11-token batch and timed the forward with CUDA events. In the separate stock diagnostic trace, dense Marlin accounted for 3.2 ms of 32.9 ms of named kernel work. Long gaps separated GPU launches.

Selective graph replay reduced the clean forward to 45.3 ms. The fused RDA kernel then scanned each short sequence in registers and wrote its final state once. This replaced the multi-kernel chunk-prefill operation on this shape and reduced the clean forward to 29.5 ms. All four profiled arms kept the same checkpoint boundary and batch composition.

The stock diagnostic captured 1,677 kernels. The final diagnostic captured 1,384, including 18 short RDA kernel calls totaling 0.59 ms. Dense Marlin took 3.4 ms in the final diagnostic. Diagnostic tracing itself extends elapsed time. Reported serving improvements use the ten unmarked trials. [Kernel traces](trace-tail.json) · [Shared-step timings](comparison.json)

vLLM’s own one-second TTFT histogram bucket rose from 60/80 requests to 80/80. Mean server queue time moved from 134 to 129 ms. Mean prefill time moved from 434 to 392 ms. The above-boundary timing stages recorded 0 prefix-hit tokens and 0 preemptions. [Native counters](native-metrics.json)

## Output quality and cache reuse

The final plain image returned all eight requested readings on 80/80 edge prompts and 3/3 shared-prefix prompts. On paired edge prompts, 62/80 full 32-token greedy strings matched the plain control. Exact text through the first normal stop matched on 75/80. The harness deliberately forced 32 output tokens. These checks establish recall on this workload and quantify the observed textual differences.

Three additional 2,436-token prompts were each replayed verbatim. Cold requests had [0, 0, 0] prefix-hit tokens. Warm requests had [2432, 2432, 2432]. Exact recall passed on 3/3 cold and 3/3 warm requests. The independent FP32 check covered fresh, initialized and mixed state. Maximum absolute output error was 3.81 × 10⁻⁶, maximum stored-state error was 1.19 × 10⁻⁷, and untouched slots matched exactly. [Numerical check](export-logs/short-validation.txt) · [Paired quality](plain-quality.json) · [Cache checks](guard-results.json)

## Other serving loads

The separate ten-user mixed-prompt workload went from 1.091 s to 1.062 s p95. It met the target on 0/5 candidate bursts. Three larger short-prompt bursts at each width checked the effect of using fewer CUDA graph buckets. The table gives median per-burst p95 and output rate.

| Clients | Stock p95 | Final p95 | Stock output tokens/s | Final output tokens/s | Final completions | Final peak KV use |
|---:|---:|---:|---:|---:|---:|---:|
| 41 | 0.938 s | 0.909 s | 514 | 531 | 123/123 | 24.3% |
| 97 | 2.124 s | 2.069 s | 575 | 588 | 291/291 | 54.0% |
| 193 | 4.822 s | 4.736 s | 590 | 599 | 579/579 | 99.1% |

The monitored experiment lasted 46.2 minutes through cleanup. The original service completed an authenticated Raon stream on port 8000 at 04:33:09 IST on 12 December 2026. The unit and process arguments matched their pre-experiment hashes. The optimized image is available as raon-tail-finalplain:probe1 on the experiment Docker store. [Restoration record](restoration.json)

[Method and exact workload](METHOD.md) · [Source-checked kernel patch](build/short-rda/short-rda.patch) · [Graph change](build/selective/limit.py) · [Image IDs](image-ids.txt) · [Raw requests and Prometheus scrapes](results) · [Profiler databases](traces)
