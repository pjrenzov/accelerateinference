# Raon A100 stress test and kernel recovery

**On the same ten-user bursts, the kernel change reduced uninstrumented p95 time to first visible content from 1.098 s to 0.901 s (17.9%).** Standard vLLM missed the provisional 1.00 s target in all 20 bursts. Patched vLLM passed 20 of 20. All 200 requests completed in each arm. The original service is active on port 8000.

## The abrupt drop

Each paired burst had eight users. The first seven prompts were identical within each pair. The last prompt grew by eight tokens and had a different first numeric reading to avoid warming its prefix. The measured prefix-hit count was zero. The schedule alternated the two sides across five pairs. Each arm replayed identical request hashes.

| Serving arm | 2,428 tokens, pooled p95 | 2,436 tokens, pooled p95 | High-side passing bursts |
|---|---:|---:|---:|
| Standard vLLM | 0.940 s | 1.080 s | 0/5 |
| Standard + profiler, return run | 0.939 s | 1.087 s | 0/5 |
| Patched + profiler | 0.773 s | 0.911 s | 5/5 |
| Patched vLLM | 0.775 s | 0.913 s | 5/5 |

At eight users, the plain baseline's pooled p95 rose from 0.940 s at 2,428 tokens to 1.080 s at 2,436. The last prompt ran as 2,432 + 4 tokens on the high side. Its extra shared forward took 138 ms in the representative clean profiler replay. Both sides had zero prefix hits.

The fork uses aligned recurrent-state caching and selected an attention block size of 2,432 tokens. The large-batch kernel change speeds the preceding GPU work. The small final forward still occurs. The shared GPU spans include dispatch gaps. Kineto sums below count named kernels across streams.

## How the profiler changed the diagnosis

vLLM showed that the ten-user baseline averaged 234 ms in its queue and used less than 5% KV cache in the sampled burst. The profiler saw six waiting requests between scrapes and identified five prefill batches. Their clean GPU spans were approximately 153, 243, 245, 229 and 226 ms. The manually marked diagnostic replay captured the last user’s shared batch.

The marked ten-user prefill traced 2,978 prompt tokens plus eight decode tokens. Dense Marlin took 84.8 of 227.1 ms of summed kernel time. The patch used BF16 GEMM for large dense batches. Dense Marlin fell to 3.3 ms, other GEMMs rose from 6.8 to 50.4 ms, and the total fell to 183.3 ms. Deep tracing was excluded from SLA timing.
Marlin MoE remained at 61.9 ms before and 61.8 ms after. Both captured batches had 2,986 total scheduled tokens. Replaceable dense weights still came from the same NVFP4 checkpoint. The code materialized BF16 values at load, selected BF16 matrix multiplication at 256 rows or more for eligible dense layers, and retained Marlin for smaller batches. All 114 eligible layers passed the on-device numerical comparison. The largest relative L2 error was 0.00320.

The cliff itself showed the same hotspot. On the identical 4,067-token high-side batch, dense Marlin consumed 113.6 ms originally and 3.9 ms after changing the kernel path. Summed kernel time fell from 300.0 to 238.3 ms. The extra four-token tail still ran.

## Matched holdouts

Twenty bursts each contained ten fresh deterministic prompts with the incident lengths. The two independent ten-burst blocks each had 100 requests. Confidence intervals resample whole matched bursts. Four separate bursts per arm requested 32 output tokens and log probabilities for output checks.

| Serving arm | Completed | P95 | Two block p95s | Requests within 1 s | Exact eight-number answers |
|---|---:|---:|---:|---:|---:|
| Standard vLLM | 200/200 | 1.098 s | 1.097 / 1.101 s | 120/200 | 40/40 |
| Standard + profiler | 200/200 | 1.114 s | 1.115 / 1.114 s | 120/200 | 40/40 |
| Patched + profiler | 200/200 | 0.905 s | 0.905 / 0.905 s | 200/200 | 40/40 |
| Patched vLLM | 200/200 | 0.901 s | 0.901 / 0.901 s | 200/200 | 40/40 |

Paired p95 change on the uninstrumented servers was -0.197 s (burst bootstrap 95% interval -0.200 to -0.196 s). Full response strings matched standard vLLM on 25/40 patched plain prompts and 30/40 unmodified profiler prompts. The narrow numeric recall check covered 320 requested readings per arm. General model quality was outside this test.

## Offered traffic, monitoring and recovery

The baseline used continuous batching, prefix and KV caching, chunked prefill, asynchronous scheduling and CUDA graphs. Random draws covered 1-248 users and 264-99,915 input tokens. Separate warm-ups exercised the 256- and 100,000-token endpoints. A separate 256-user endpoint control sent 256-token prompts and completed 256/256 on the standard profiler image.

The random manifest precommitted 250 draws at seed 127719. Sampling combined full-range uniform, log-scale, small and medium bands. Each request drew its own length and each burst released all users together. Approximately a quarter of draws were eligible for deliberately primed shared prefixes. Private draws used independent prompts. Discovery stopped after 50 paired draws once a repeatable candidate emerged. Follow-up probes used the same GPU and separate warm-ups. The earlier eager pilot is excluded from the comparisons.

In the 50 matched bursts, standard vLLM completed 1,047 of 1,839 requests and timed out 792. The profiler completed 1,050. Both passed 16 bursts. The baseline queue peaked at 237, KV use at 28.7%, and preemptions at zero.

Across the 40 random bursts completed by both arms, median profiler change in burst p95 was 1.27%. Deep captures were off in that estimate. Timeouts used a 60 s client deadline for multi-user bursts. The CSV includes p95 lower bounds over every arrival, including censored streams.

The 124-user private burst had prompts from 294 to 98,904 tokens. Standard vLLM completed 15/124, while patched plain vLLM completed 19/124. The next matched two-user burst returned to 0.746 s and 1.925 s respectively. At the selected mix, nested user-count tests put the standard bracket at 8 passing / 9 failing, and the patched bracket at 10 / 11. Each bracket applies to that specific ordered prompt mix.

The KV capacity tradeoff was 26.8% fewer cached tokens at the same 0.78 GPU-memory setting. The 100,000-token warm request completed on all serving images. The uninstrumented patched server replayed a primed shared-prefix control and reported 43776 cached prompt tokens.

## Recovery after the 124-user overload

The first post-overload light probe in the uninstrumented patched artifact took 1.925 s. A fresh control measured five light bursts before the 124-user overload and consecutive light bursts afterward. Each light burst used fresh prompts of 2,679 and 5,820 tokens. The queue had to show zero running and waiting requests before the next burst. All prompt hashes matched between arms.

**Standard with profiler.** The warmed median pre-overload p95 was 0.741 s. The heavy burst completed 16/124. The first light probe returned 0.747 s p95. The first of three consecutive passing probes began 1.69 s after the overload client's final response. All three had completed by 6.84 s. The separate 256-user, 256-token endpoint control completed 256/256 at 5.876 s p95.

**Patched with profiler.** The warmed median pre-overload p95 was 0.625 s. The heavy burst completed 19/124. The first light probe returned 0.627 s p95. The first of three consecutive passing probes began 1.68 s after the overload client's final response. All three had completed by 6.40 s. The separate 256-user, 256-token endpoint control completed 256/256 at 4.919 s p95.

These times bound recovery at the probe cadence. The client stopped heavy requests at its deadline. Remaining above that offered load continuously was outside the test. [Per-probe evidence](recovery-results.json).

## Environment and evidence

One A100-SXM4-40GB, driver 580.196.07, KRAFTON vLLM 7dcdc8a35f1d76a03fa74af6c022ff6be0ef3bf0, Raon-1-mini NVFP4 revision 8ccc6b00cca31b79384eef106cc6e53b5d693b11, tokenizer revision 0e4f53b9a81dd0fac2da1cf0967a8a960b9f7e25, profiler 3b9abb68288f6063113b1b868511e0431f5117b1. Each benchmark image served loopback port 18001 with max model length 100,128, 256 sequence slots and 4,096 batched tokens. Elapsed time from run creation through the authenticated restoration check was 121.9 minutes.

The restored two-slot production unit and process argument hashes matched their originals. The retained experimental images are `raon-dense-base:a100-v1` and `raon-dense-prof:a100-v1`. The evidence covers this single GPU, Raon build and synthetic workload. Kubernetes deployment behavior was outside the experiment.

| Evidence | File or directory |
|---|---|
| Paired random schedule, failures, censoring and drain times | [randomized-pairs.csv](randomized-pairs.csv), [random-manifest.json](random-manifest.json) |
| Joined client, vLLM and profiler metrics | [cells.csv](cells.csv) |
| Paired confirmation and numerical answer checks | [matched-confirm.json](matched-confirm.json), [reading-accuracy.json](reading-accuracy.json) |
| Cliff latency and per-request scheduler/GPU joins | [cliff-results.json](cliff-results.json), [cliff-steps.json](cliff-steps.json) |
| Named kernel durations for the same prefill | [Original](randomprof-families.json), [patched](optcheck-families.json) |
| Raw per-request plans, responses, Prometheus scrapes and Kineto/SQLite traces | [results](results/), [traces](traces/) |
| GPU utilization, power, clocks, thermals and memory | [gpu-samples.csv](gpu-samples.csv) |
| Kernel implementation, parent image IDs and launch configuration | [patch](build/dense-prefill/patch.py), [Dockerfile](build/dense-prefill/Dockerfile), [logs](export-logs/), [launcher](scripts/control.sh) |
| Restoration and cleanup | [restoration.json](restoration.json), [cleanup.txt](cleanup.txt) |

VM evidence directory: `/home/admin2/raon-experiments/20261211T194157Z`.
