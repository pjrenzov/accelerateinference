# Raon four-token tail experiment

## Traffic and target

The provisional target was one second at p95 from release of a client burst to first non-whitespace streamed content, with every request completing. The client used the same VM and authenticated loopback endpoint in each arm. Each timing burst used eight concurrent requests, greedy decoding and eight generated tokens. A separate 32-token replay tested output quality.

The first seven prompts contained 1,072, 1,390, 1,312, 504, 1,728, 1,549 and 1,629 tokens. The last prompt contained either 2,428 or 2,436 tokens. The first seven prompts were identical within each pair. The last prompt had a different first reading to prevent a prefix hit across the two sides. All arms replayed identical per-request input hashes, output limits and burst order. Five seeds reproduced the earlier plain and resident-BF16 runs. Five additional seeds tested repeatability. The order of the high and low cases alternated. Each arm warmed at 256, 4,096 and 100,000 input tokens, then warmed both edge shapes.

The client saved request IDs, prompt hashes, dispatch times, time to first visible content, completion times, actual token counts and native Prometheus scrapes. Reported client p95 pools 80 requests per side. Passing bursts use their own eight-request p95. The harness waited for three consecutive idle observations between bursts. Quality, deep diagnostic and warm-up stages were excluded from latency statistics.

## Serving configuration

Every candidate descended from the original packed Raon NVFP4 image on the same A100-SXM4 40 GB. The test used vLLM fork 7dcdc8a35f1d76a03fa74af6c022ff6be0ef3bf0 and profiler source 3b9abb68288f6063113b1b868511e0431f5117b1. The server used 256 slots, a 4,096-token scheduling budget, max model length 100,128, async scheduling, continuous batching, prefix caching, chunked prefill and GPU memory utilization 0.78. Separate container homes used the same initial compiler-cache snapshot. The model mounts were read-only.

Stock requested full and piecewise CUDA graphs. This pinned Raon implementation lacks the normal compiled mixed-batch path. The first candidate enabled vLLM’s breakable CUDA graph wrapper. Attention that depends on the live request metadata executes at a break between captured segments. The next candidate registered seven mixed graph sizes up to 32 tokens and seventeen full-decode graph sizes up to 256. Larger mixed steps follow the eager path. For decode widths between two retained sizes, vLLM can pad to the next size. Three additional bursts at each of 41, 97 and 193 clients checked this tradeoff on the plain images. Each request in those checks had 256 input and 16 output tokens.

The recurrent-kernel candidate added a short, non-speculative, variable-length scan to the selective graph arm. It uses one state slot per request, loads an initialized state or zeros for a fresh row, and commits the final state once. The model retains the regular convolution, value scaling, cache checkpoints and Marlin dense implementation. The numerical test compares outputs and stored states with an independent FP32 recurrence, including uninitialized rows and untouched sentinel slots.

## Attribution and cache checks

The profiler joined the last request ID to scheduler membership, batch composition and shared-forward CUDA events. On the high side, the scheduler split 2,436 prompt tokens into 2,432 plus four. Seven decode tokens from the other requests shared that four-token continuation. Clean forward timings came from the unmarked serving trials. A separately marked replay captured device kernel names and start/end times for the same 11-token batch. Kineto increases the measured span. Its traced elapsed time and the sum of kernel durations must be interpreted on that diagnostic replay.

The checkpoint tests used fresh synthetic prompts, then replayed exactly the same 2,436-token inputs. vLLM’s counter delta records whether it reused the first 2,432 tokens. A separate 3,500-token workload reused a shared prefix across different suffixes. Quality comparisons distinguish exact eight-number recall from exact full strings and log probabilities. The synthetic client forced 32 output tokens even after a normal stop token.

The reproducible runner, source-checked image changes, request records and analysis scripts are included in this directory. [Serving command](scripts/control.sh) · [Replay](scripts/replay.py) · [CUDA graph configuration](scripts/selective-phase.sh) · [RDA change](build/short-rda/short-rda.patch)
