# Stock Raon evidence on one A100

Archive commit `e0b2f3dcd98d673f7b90ebb6ea4f5eb74d2b884c`. Capture run `20261212T072116Z`. The provisional target is one second from burst release to first non-whitespace content, with all arrivals completing.

| Case | Original anchor | L1 | L2 at anchor | L3 scheduled requests by monitoring run | L4 diagnostic only | Fidelity and gaps |
|---|---|---|---|---|---|---|
| [124 users](users-124.json) | 20261211T194157Z/standard/random-021 | 15/124 completed, 16 visible, all-arrival p95 ≥ 60.654 s | peak waiting 121, KV 8.8%, preemptions 0 | randomprof 18/124, edgebase 18/124, diag256 18/124 | 2 joined captures, request 1, capture 1657 | Unrelated intervening stages omitted. Original plain timing has no L3. Verified ordered prompt hashes and deadline. |
| [256 users](users-256.json) | 20261211T194157Z/edgebase/endpoint-256-by-256 | 256/256 completed, median burst p95 5.876 s | peak waiting 224, KV 71.6%, preemptions 0 | edgebase 256/256 | 2 joined captures, request 220, capture 7013 | Unrelated intervening stages omitted. Original endpoint has L3. Verified ordered prompt hashes and deadline. |
| [97 users](users-97.json) | 20261211T221703Z/stockplain/width-97-1 | 97/97 completed, median burst p95 2.124 s. Clean replay median 2.112 s (width-97-2) | peak waiting 51, KV 54.4%, preemptions 0 | monitor 97/97, monitor 97/97, monitor 97/97 | 2 joined captures, request 96, capture 14019 | Unrelated intervening stages omitted. Original plain timing has no L3. Verified ordered prompt hashes and deadline. |
| [193 users](users-193.json) | 20261211T221703Z/stockplain/width-193-1 | 193/193 completed, median burst p95 4.822 s. Clean replay median 4.755 s (width-193-2) | peak waiting 156, KV 99.3%, preemptions 0 | monitor 193/193, monitor 193/193, monitor 193/193 | 2 joined captures, request 192, capture 36626 | Unrelated intervening stages omitted. Original plain timing has no L3. Verified ordered prompt hashes and deadline. |

The 124-user stock standard, randomprof and edgebase bursts completed 15, 17 and 16 requests respectively. The 256-user diagnostic also recorded its own unmarked overload precondition. That run has a separate ID and counts. A timeout with no observed membership has queue evidence only. Each case file provides a separate timeline for each burst, its ordered conditioning history, sample intervals, censorship counts and database-local event IDs. In the three 193-user monitoring bursts, the scheduler recorded 3, 3 and 2 cache deferrals and zero native preemptions. Kernel time is shared batch work.

Plain stock and instrumented workers can reserve different KV capacities at the same 0.78 utilization setting. The initial native cache configuration in every run records the actual capacity. The 124-user lower bound uses client-observed timeout times, including timer rounding beyond the configured 60 seconds.

The width controls reproduced three distinct prompt sets in monitoring mode. Each diagnostic used the monitoring repetition nearest the median failing burst p95. The 124-user marker used index 1, which entered a prefill several seconds after release in edgebase. Index 220 entered a late prefill wave in the 256-user archive. The absolute clock and unfiltered source records are in private evidence.

## Archived controls

The [archive coverage table](stage-coverage.md) and [machine-readable inventory](archive-audit.json) include recovery probes and earlier modified arms, with a separate row per arm and stage. The [ten-user audit](ten-user-audit.json) checks ordered hashes, output limits, deadlines and ordered batch composition. S kernel-capture has related deep traces. The exact earlier modified random-028 trace is unavailable. T confirm uses a different intervention and deadline.

## Capture and restoration

The experimental containers occupied 25.49 A100-minutes measured from launch to post-snapshot removal. The service reservation was 25.53 minutes through systemd restart and 26.70 minutes through the authenticated stream check. These are elapsed times on the existing VM. [Phase timestamps](phases.log) and the [authenticated restoration check](restoration.json) record the boundaries.

[Incident index](incidents.json) · [Pending proposals and budgets](proposals.json) · [Manifest and checksums](manifest.json) · [Validation](validation.json) · [Checksums](SHA256SUMS)

## Verified diagnostic paths


- **users-124**. Request 1 in random-021 was scheduled at 4083.0 ms. Nearest native scrape 3983.1 ms, 41.0 waiting. Member 1646 → batch 1644 → CUDA 1654 → capture 1657 with 1928 device kernels. All IDs in this chain belong to 20261212T072116Z/diag124/random-021.

- **users-256**. Request 220 in endpoint-256-by-256 was scheduled at 4724.9 ms. Nearest native scrape 4984.5 ms, 44.0 waiting. Member 6869 → batch 6755 → CUDA 7012 → capture 7013 with 1965 device kernels. All IDs in this chain belong to 20261212T072116Z/diag256/endpoint-256-by-256.

- **users-97**. Request 96 in width-97-2 was scheduled at 1877.4 ms. Nearest native scrape 1980.9 ms, 6.0 waiting. Member 13925 → batch 13828 → CUDA 14018 → capture 14019 with 1861 device kernels. All IDs in this chain belong to 20261212T072116Z/diag97/width-97-2.

- **users-193**. Request 192 in width-193-2 was scheduled at 4281.3 ms. Nearest native scrape 3982.9 ms, 26.0 waiting. Member 36465 → batch 36313 → CUDA 36625 → capture 36626 with 1965 device kernels. All IDs in this chain belong to 20261212T072116Z/diag193/width-193-2.

## Rechecking the bundle

Run `python3 -B validate.py --archive` here to check the portable files and archived Git objects. Run `python3 -B validate.py --raw` in the same folder on the VM to reopen all primary files and recheck their SHA-256 digests.

The private VM evidence root is `~/raon-captures/20261212T072116Z/`. The manifest lists paths relative to that root.
