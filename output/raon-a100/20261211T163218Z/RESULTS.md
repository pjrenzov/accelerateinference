# Raon A100 experiment

Both two-slot images passed twice at 0.28125 requests/s and failed twice at 0.3125 requests/s against the provisional one-second client p95 target. Each repeat offered 48 short requests. At 0.3125 requests/s, p95 was 13.832 and 13.410 seconds for baseline and 12.933 and 11.481 seconds with the profiler.

Across the two failing profiler repeats, every batch with a queue had two running requests. The scheduler logged 92 sequence-slot deferrals, zero cache deferrals and zero preemptions. Raising only the sequence limit to four produced p95 of 0.350 and 0.346 seconds on the same traffic. At 0.50 requests/s it still passed twice, with p95 of 0.358 and 0.353 seconds. That was the highest four-slot rate tested. Its first failing rate remains unmeasured.

The clean 0.375 requests/s burst peaked at 11 waiting on both original images. Recovery took 71.1 seconds after offered traffic returned to 0.140625 requests/s. With four slots, all 80 arrivals completed and the waiting gauge stayed at zero. The marked two-slot burst captured 3,037 kernels, peaked at 13 waiting and recovered in 113.8 seconds. There were no container restarts or OOM kills during measurement.

Nineteen schedules, including warm-up, matched byte for byte across baseline and profiler. They offered 816 arrivals per image. All 764 requests that completed on both had matching prompt and output token counts. At 0.25 requests/s, capture-off p95 and completed throughput differences were within repeat variation.

## Deliverables

| File | Contents |
| --- | --- |
| [Two-page report](raon-a100-report.pdf) | Capacity, matched p95, burst timeline, diagnosis and mitigation |
| [Stage results](results.csv) and [matched replays](matched-replays.csv) | Counts, latency, offered and completed rates, tokens, GPU health, queue and KV use |
| [Timeline](timeline.csv) and [trace summary](trace-summary.json) | Stage boundaries, repeated breaches, shared batches, capture and recovery |
| [Raw incident database](traces/profile/profiling.sqlite) | Buffered scheduler and GPU events, including compressed raw CUDA kernel activities |
| [Requests and metrics](results/) and [prompt pool](schedule.jsonl) | Per-request timestamps, fixed arrival plans, full Prometheus scrapes and GPU samples |
| [Method](METHOD.md) and [scripts](scripts/) | Workload construction, denominator definitions, Dockerfiles, replay and analysis |
| [Runtime inventory](runtime.txt), [source](source.txt) and [image IDs](restoration.json) | Model and tokenizer revisions, vLLM fork, profiler source and built image identifiers |
| [Validation](validation.json), [restored flags](restored-config.json) and [timing](timing.json) | Trace integrity, successful authenticated stream, original launch arguments and elapsed time |

The original port 8000 service is active and enabled with two sequence slots. The temporary Docker daemon and restoration timer are stopped. Built images remain in the isolated Docker data directory for reuse. The VM run directory is `/home/admin2/raon-experiments/20261211T163218Z`.
