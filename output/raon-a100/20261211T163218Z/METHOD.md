# How to read this experiment

The provisional demo target is a p95 of at most 1.000 s from client send to the first streamed content containing a non-whitespace character. The timestamps use the VM's wall clock, so client arrivals, server scrapes, scheduler events and timed Kineto captures share a time base. Arrival pacing uses a monotonic clock.

## Workload and rates

The client runs in a separate process on the VM and uses loopback port 18000. A fixed plan defines every request's intended arrival, synthetic prompt index, request ID and output limit. The generator varies the first user tokens per request and stage. The same stage name reproduces the same requests for either image. The token count reported in the final SSE usage chunk is authoritative. Greedy decoding, thinking disabled and ignored EOS give fixed output lengths of 64 or 256 tokens. One two-token probe is present in each burst to bound capture cost. The matched control sends the same probe without a marker. Mixed stages assign one in five requests a roughly 2,048-token prompt.

A short stage starts with a drained queue and offers 48 arrivals. Two independent prompt sets are used at each tested rate. The last pass and first fail refer to tested rates and this finite stage length. Each repeat has about two or three observations in its upper 5 percent. Rates between the two endpoints and long-term stability require further measurement.

The client records missed arrivals when its cap of 32 concurrent streams is reached. A sent request has a 90-second total timeout. Each request retains its intended and actual send timestamps, first and last visible content, terminal timestamp, terminal status and token usage. The 50 ms dispatch delay count measures client timing. Client p50 and p95 include successful streams with visible content. Sent errors, empty streams, timeouts and missed arrivals have separate counts. Offered and sent rates use the planned offer window. Completed requests/s and generated tokens/s divide successful completions or tokens by time from first scheduled arrival through the last terminal event, including drain. Successful-request token throughput at the client excludes unreported output from aborted streams.

## Queue and capture

The raw metrics files contain timestamp, HTTP response status and the complete Prometheus exposition. A separate CSV records GPU utilization, allocated device memory, temperature and power about every two seconds. Server queue time and server TTFT come from changes in their histogram sums and counts. Their measurement boundaries differ from the client timestamps. A gauge maximum means the highest sample. Scheduler events provide finer detail on the profiler image.

Ordinary monitoring uses the repository's adapter hooks with periodic deep capture disabled. Within a trace burst, the driver marks one preselected request halfway through the high-rate phase after the sustained stages have established a breach. This is a manually configured diagnostic replay. The marker also covers work executed with another request in the same GPU batch. The profiler recipe adds wall-clock start and end fields around Kineto capture. GPU forward timings cover a shared worker batch. Summed kernel durations can overlap.

Recovery time is measured from the first scheduled arrival at the reduced rate to the later of two observations. One is the first of two consecutive scrapes with zero waiting requests. The other is the first arrival in a run of three successful return-phase requests with first content within one second. The final ten return arrivals provide a separate latency check. This definition includes the scrape interval and applies to each burst independently.

## Files

- `schedule.jsonl` holds the fixed prompt pool. `scripts/bench.py` applies the deterministic prefix variation. `results/<image>/<stage>/plan.json` holds exact offsets, prompt indices and output limits. The image labels are `baseline`, `profile` and the mitigation label, with separate smoke-test labels.
- Each stage includes `requests.jsonl`, `metrics.jsonl.gz`, `gpu.csv` and `summary.json`. Marked stages also include `events.jsonl`. Derived `batches.csv` files join scheduler and CUDA timing by step ID.
- `traces/<image>/profiling.sqlite` contains the raw profiler events. Join `event.id` to `capture_raw.event_id` and decompress the zlib blob as JSON to read device activities. The exporter makes a consistent SQLite backup.
- `results.csv` summarizes stages. `matched-replays.csv` verifies the plans and paired token counts. `steady-overhead.json` compares two capture-off repeats per image at the lowest common passing short-turn rate. `timeline.csv` aligns stages, p95 breaches, burst phases, diagnostic capture and recovery. `trace-summary.json` includes wait reasons, shared batch widths, GPU timing and kernel counts. The `metrics-names.txt` inventory lists actually exported vLLM series.
- `scripts/Dockerfile.base`, `scripts/Dockerfile.profiler`, `scripts/build.sh` and `scripts/server.sh` define image creation and launch. `source.txt`, `provenance.txt`, `inventory.txt`, `runtime.txt` and `logs/build.log` identify the hardware, model, tokenizer, source, working flags and image IDs. Container lifecycle and OOM status are in `logs/*.state`.
