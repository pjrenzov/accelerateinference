# Archive coverage by case, run, arm and stage

L1 counts use the original gate. L3 counts require request membership plus the matching shared CUDA event. L4 counts require a joined, decompressed device trace. A dash means this arm has no snapshot.

| Case | Run / arm / stage | L1 completed / visible / users | L2 scrapes | L3 scheduled / batches | L4 captures |
|---|---|---:|---:|---:|---:|
| users-124 or recovery context | 20261211T194157Z/edgebase/recovery-before-0 | 2 / 2 / 2 | 5 | 2 / 11 | 0 |
| users-124 or recovery context | 20261211T194157Z/edgebase/recovery-before-1 | 2 / 2 / 2 | 4 | 2 / 11 | 0 |
| users-124 or recovery context | 20261211T194157Z/edgebase/recovery-before-2 | 2 / 2 / 2 | 4 | 2 / 11 | 0 |
| users-124 or recovery context | 20261211T194157Z/edgebase/recovery-before-3 | 2 / 2 / 2 | 4 | 2 / 11 | 0 |
| users-124 or recovery context | 20261211T194157Z/edgebase/recovery-before-4 | 2 / 2 / 2 | 4 | 2 / 11 | 0 |
| users-124 or recovery context | 20261211T194157Z/edgebase/random-021 | 16 / 17 / 124 | 64 | 18 / 214 | 0 |
| users-124 or recovery context | 20261211T194157Z/edgebase/recovery-after-0 | 2 / 2 / 2 | 4 | 2 / 11 | 0 |
| users-124 or recovery context | 20261211T194157Z/edgebase/recovery-after-1 | 2 / 2 / 2 | 4 | 2 / 11 | 0 |
| users-124 or recovery context | 20261211T194157Z/edgebase/recovery-after-2 | 2 / 2 / 2 | 4 | 2 / 11 | 0 |
| users-124 or recovery context | 20261211T194157Z/edgebase/recovery-after-3 | 2 / 2 / 2 | 4 | 2 / 11 | 0 |
| users-124 or recovery context | 20261211T194157Z/edgebase/recovery-after-4 | 2 / 2 / 2 | 4 | 2 / 11 | 0 |
| users-256 | 20261211T194157Z/edgebase/endpoint-256-by-256 | 256 / 256 / 256 | 9 | 256 / 33 | 0 |
| ten-user context | 20261211T194157Z/edgebase/kernel-capture | 10 / 10 / 10 | 6 | 10 / 12 | 8 |
| ten-user context | 20261211T194157Z/optbare/confirm-00 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/optbare/confirm-01 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/optbare/confirm-02 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/optbare/confirm-03 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/optbare/confirm-04 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/optbare/confirm-05 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/optbare/confirm-06 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/optbare/confirm-07 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/optbare/confirm-08 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/optbare/confirm-09 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/optbare/confirm-10 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/optbare/confirm-11 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/optbare/confirm-12 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/optbare/confirm-13 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/optbare/confirm-14 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/optbare/confirm-15 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/optbare/confirm-16 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/optbare/confirm-17 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/optbare/confirm-18 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/optbare/confirm-19 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/optbare/random-028 | 10 / 10 / 10 | 4 | — | 0 |
| users-124 or recovery context | 20261211T194157Z/optbare/random-021 | 19 / 19 / 124 | 64 | — | 0 |
| users-124 or recovery context | 20261211T194157Z/optbare/random-022 | 2 / 2 / 2 | 5 | — | 0 |
| ten-user context | 20261211T194157Z/optcheck/confirm-00 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/optcheck/confirm-01 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/optcheck/confirm-02 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/optcheck/confirm-03 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/optcheck/confirm-04 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/optcheck/confirm-05 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/optcheck/confirm-06 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/optcheck/confirm-07 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/optcheck/confirm-08 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/optcheck/confirm-09 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/optcheck/confirm-10 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/optcheck/confirm-11 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/optcheck/confirm-12 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/optcheck/confirm-13 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/optcheck/confirm-14 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/optcheck/confirm-15 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/optcheck/confirm-16 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/optcheck/confirm-17 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/optcheck/confirm-18 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/optcheck/confirm-19 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/optcheck/kernel-capture | 10 / 10 / 10 | 5 | 10 / 12 | 8 |
| users-124 or recovery context | 20261211T194157Z/optrecover/recovery-before-0 | 2 / 2 / 2 | 5 | 2 / 11 | 0 |
| users-124 or recovery context | 20261211T194157Z/optrecover/recovery-before-1 | 2 / 2 / 2 | 3 | 2 / 11 | 0 |
| users-124 or recovery context | 20261211T194157Z/optrecover/recovery-before-2 | 2 / 2 / 2 | 3 | 2 / 11 | 0 |
| users-124 or recovery context | 20261211T194157Z/optrecover/recovery-before-3 | 2 / 2 / 2 | 3 | 2 / 11 | 0 |
| users-124 or recovery context | 20261211T194157Z/optrecover/recovery-before-4 | 2 / 2 / 2 | 3 | 2 / 11 | 0 |
| users-124 or recovery context | 20261211T194157Z/optrecover/random-021 | 19 / 19 / 124 | 63 | 20 / 241 | 0 |
| users-124 or recovery context | 20261211T194157Z/optrecover/recovery-after-0 | 2 / 2 / 2 | 3 | 2 / 11 | 0 |
| users-124 or recovery context | 20261211T194157Z/optrecover/recovery-after-1 | 2 / 2 / 2 | 3 | 2 / 11 | 0 |
| users-124 or recovery context | 20261211T194157Z/optrecover/recovery-after-2 | 2 / 2 / 2 | 3 | 2 / 11 | 0 |
| users-124 or recovery context | 20261211T194157Z/optrecover/recovery-after-3 | 2 / 2 / 2 | 3 | 2 / 11 | 0 |
| users-124 or recovery context | 20261211T194157Z/optrecover/recovery-after-4 | 2 / 2 / 2 | 3 | 2 / 11 | 0 |
| users-256 | 20261211T194157Z/optrecover/endpoint-256-by-256 | 256 / 256 / 256 | 8 | 256 / 35 | 0 |
| ten-user context | 20261211T194157Z/plaincheck/confirm-00 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/plaincheck/confirm-01 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/plaincheck/confirm-02 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/plaincheck/confirm-03 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/plaincheck/confirm-04 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/plaincheck/confirm-05 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/plaincheck/confirm-06 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/plaincheck/confirm-07 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/plaincheck/confirm-08 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/plaincheck/confirm-09 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/plaincheck/confirm-10 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/plaincheck/confirm-11 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/plaincheck/confirm-12 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/plaincheck/confirm-13 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/plaincheck/confirm-14 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/plaincheck/confirm-15 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/plaincheck/confirm-16 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/plaincheck/confirm-17 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/plaincheck/confirm-18 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/plaincheck/confirm-19 | 10 / 10 / 10 | 4 | — | 0 |
| users-124 or recovery context | 20261211T194157Z/randomprof/random-021 | 17 / 17 / 124 | 64 | 18 / 225 | 0 |
| users-124 or recovery context | 20261211T194157Z/randomprof/random-022 | 2 / 2 / 2 | 4 | 2 / 11 | 0 |
| ten-user context | 20261211T194157Z/randomprof/random-028 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/randomprof/confirm-00 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/randomprof/confirm-01 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/randomprof/confirm-02 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/randomprof/confirm-03 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/randomprof/confirm-04 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/randomprof/confirm-05 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/randomprof/confirm-06 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/randomprof/confirm-07 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/randomprof/confirm-08 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/randomprof/confirm-09 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/randomprof/confirm-10 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/randomprof/confirm-11 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/randomprof/confirm-12 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/randomprof/confirm-13 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/randomprof/confirm-14 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/randomprof/confirm-15 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/randomprof/confirm-16 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/randomprof/confirm-17 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/randomprof/confirm-18 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/randomprof/confirm-19 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T194157Z/randomprof/kernel-capture | 10 / 10 / 10 | 6 | 10 / 12 | 8 |
| users-124 or recovery context | 20261211T194157Z/standard/random-021 | 15 / 16 / 124 | 64 | — | 0 |
| users-124 or recovery context | 20261211T194157Z/standard/random-022 | 2 / 2 / 2 | 4 | — | 0 |
| ten-user context | 20261211T194157Z/standard/random-028 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T221703Z/finalplain/confirm-00 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T221703Z/finalplain/confirm-01 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T221703Z/finalplain/confirm-02 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T221703Z/finalplain/confirm-03 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T221703Z/finalplain/confirm-04 | 10 / 10 / 10 | 4 | — | 0 |
| users-97 | 20261211T221703Z/finalplain/width-97-0 | 97 / 97 / 97 | 5 | — | 0 |
| users-97 | 20261211T221703Z/finalplain/width-97-1 | 97 / 97 / 97 | 5 | — | 0 |
| users-97 | 20261211T221703Z/finalplain/width-97-2 | 97 / 97 / 97 | 5 | — | 0 |
| users-193 | 20261211T221703Z/finalplain/width-193-0 | 193 / 193 / 193 | 8 | — | 0 |
| users-193 | 20261211T221703Z/finalplain/width-193-1 | 193 / 193 / 193 | 8 | — | 0 |
| users-193 | 20261211T221703Z/finalplain/width-193-2 | 193 / 193 / 193 | 8 | — | 0 |
| ten-user context | 20261211T221703Z/graph/confirm-00 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T221703Z/graph/confirm-01 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T221703Z/graph/confirm-02 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T221703Z/graph/confirm-03 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T221703Z/graph/confirm-04 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T221703Z/recurrent/confirm-00 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T221703Z/recurrent/confirm-01 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T221703Z/recurrent/confirm-02 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T221703Z/recurrent/confirm-03 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T221703Z/recurrent/confirm-04 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T221703Z/reference/confirm-00 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T221703Z/reference/confirm-01 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T221703Z/reference/confirm-02 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T221703Z/reference/confirm-03 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T221703Z/reference/confirm-04 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T221703Z/selective/confirm-00 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T221703Z/selective/confirm-01 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T221703Z/selective/confirm-02 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T221703Z/selective/confirm-03 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T221703Z/selective/confirm-04 | 10 / 10 / 10 | 4 | 10 / 12 | 0 |
| ten-user context | 20261211T221703Z/stockplain/confirm-00 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T221703Z/stockplain/confirm-01 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T221703Z/stockplain/confirm-02 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T221703Z/stockplain/confirm-03 | 10 / 10 / 10 | 4 | — | 0 |
| ten-user context | 20261211T221703Z/stockplain/confirm-04 | 10 / 10 / 10 | 4 | — | 0 |
| users-97 | 20261211T221703Z/stockplain/width-97-0 | 97 / 97 / 97 | 5 | — | 0 |
| users-97 | 20261211T221703Z/stockplain/width-97-1 | 97 / 97 / 97 | 5 | — | 0 |
| users-97 | 20261211T221703Z/stockplain/width-97-2 | 97 / 97 / 97 | 5 | — | 0 |
| users-193 | 20261211T221703Z/stockplain/width-193-0 | 193 / 193 / 193 | 8 | — | 0 |
| users-193 | 20261211T221703Z/stockplain/width-193-1 | 193 / 193 / 193 | 8 | — | 0 |
| users-193 | 20261211T221703Z/stockplain/width-193-2 | 193 / 193 / 193 | 8 | — | 0 |

## New stock captures and conditioning stages

| Role | Run / process / stage | L1 completed / visible / users | L2 scrapes | L3 scheduled / batches | L4 captures |
|---|---|---:|---:|---:|---:|
| warm-up | 20261212T072116Z/monitor/warm-standard-256 | 1 / 1 / 1 | 72 | 1 / 8 | 0 |
| warm-up | 20261212T072116Z/monitor/warm-standard-4096 | 1 / 1 / 1 | 3 | 1 / 9 | 0 |
| warm-up | 20261212T072116Z/monitor/warm-standard-100000 | 1 / 1 / 1 | 18 | 1 / 49 | 0 |
| warm-up | 20261212T072116Z/monitor/edge-warm-2428 | 8 / 8 / 8 | 7 | 8 / 11 | 0 |
| warm-up | 20261212T072116Z/monitor/edge-warm-2436 | 8 / 8 / 8 | 4 | 8 / 12 | 0 |
| conditioning | 20261212T072116Z/monitor/width-41-0 | 41 / 41 / 41 | 4 | 41 / 19 | 0 |
| conditioning | 20261212T072116Z/monitor/width-41-1 | 41 / 41 / 41 | 4 | 41 / 19 | 0 |
| conditioning | 20261212T072116Z/monitor/width-41-2 | 41 / 41 / 41 | 4 | 41 / 19 | 0 |
| monitoring | 20261212T072116Z/monitor/width-97-0 | 97 / 97 / 97 | 5 | 97 / 23 | 0 |
| monitoring | 20261212T072116Z/monitor/width-97-1 | 97 / 97 / 97 | 5 | 97 / 23 | 0 |
| monitoring | 20261212T072116Z/monitor/width-97-2 | 97 / 97 / 97 | 5 | 97 / 23 | 0 |
| monitoring | 20261212T072116Z/monitor/width-193-0 | 193 / 193 / 193 | 8 | 193 / 36 | 0 |
| monitoring | 20261212T072116Z/monitor/width-193-1 | 193 / 193 / 193 | 8 | 193 / 35 | 0 |
| monitoring | 20261212T072116Z/monitor/width-193-2 | 193 / 193 / 193 | 8 | 193 / 35 | 0 |
| warm-up | 20261212T072116Z/diag97/warm-standard-256 | 1 / 1 / 1 | 72 | 1 / 8 | 0 |
| warm-up | 20261212T072116Z/diag97/warm-standard-4096 | 1 / 1 / 1 | 3 | 1 / 9 | 0 |
| warm-up | 20261212T072116Z/diag97/warm-standard-100000 | 1 / 1 / 1 | 18 | 1 / 49 | 0 |
| warm-up | 20261212T072116Z/diag97/edge-warm-2428 | 8 / 8 / 8 | 7 | 8 / 11 | 0 |
| warm-up | 20261212T072116Z/diag97/edge-warm-2436 | 8 / 8 / 8 | 4 | 8 / 12 | 0 |
| conditioning | 20261212T072116Z/diag97/width-41-0 | 41 / 41 / 41 | 4 | 41 / 19 | 0 |
| conditioning | 20261212T072116Z/diag97/width-41-1 | 41 / 41 / 41 | 4 | 41 / 19 | 0 |
| conditioning | 20261212T072116Z/diag97/width-41-2 | 41 / 41 / 41 | 4 | 41 / 19 | 0 |
| conditioning | 20261212T072116Z/diag97/width-97-0 | 97 / 97 / 97 | 5 | 97 / 23 | 0 |
| conditioning | 20261212T072116Z/diag97/width-97-1 | 97 / 97 / 97 | 5 | 97 / 23 | 0 |
| diagnostic | 20261212T072116Z/diag97/width-97-2 | 97 / 97 / 97 | 6 | 97 / 23 | 2 |
| warm-up | 20261212T072116Z/diag193/warm-standard-256 | 1 / 1 / 1 | 71 | 1 / 8 | 0 |
| warm-up | 20261212T072116Z/diag193/warm-standard-4096 | 1 / 1 / 1 | 3 | 1 / 9 | 0 |
| warm-up | 20261212T072116Z/diag193/warm-standard-100000 | 1 / 1 / 1 | 18 | 1 / 49 | 0 |
| warm-up | 20261212T072116Z/diag193/edge-warm-2428 | 8 / 8 / 8 | 7 | 8 / 11 | 0 |
| warm-up | 20261212T072116Z/diag193/edge-warm-2436 | 8 / 8 / 8 | 4 | 8 / 12 | 0 |
| conditioning | 20261212T072116Z/diag193/width-41-0 | 41 / 41 / 41 | 4 | 41 / 19 | 0 |
| conditioning | 20261212T072116Z/diag193/width-41-1 | 41 / 41 / 41 | 4 | 41 / 19 | 0 |
| conditioning | 20261212T072116Z/diag193/width-41-2 | 41 / 41 / 41 | 4 | 41 / 19 | 0 |
| conditioning | 20261212T072116Z/diag193/width-97-0 | 97 / 97 / 97 | 5 | 97 / 23 | 0 |
| conditioning | 20261212T072116Z/diag193/width-97-1 | 97 / 97 / 97 | 5 | 97 / 23 | 0 |
| conditioning | 20261212T072116Z/diag193/width-97-2 | 97 / 97 / 97 | 5 | 97 / 23 | 0 |
| conditioning | 20261212T072116Z/diag193/width-193-0 | 193 / 193 / 193 | 8 | 193 / 36 | 0 |
| conditioning | 20261212T072116Z/diag193/width-193-1 | 193 / 193 / 193 | 8 | 193 / 35 | 0 |
| diagnostic | 20261212T072116Z/diag193/width-193-2 | 193 / 193 / 193 | 9 | 193 / 35 | 2 |
| warm-up | 20261212T072116Z/diag124/warm-standard-256 | 1 / 1 / 1 | 72 | 1 / 8 | 0 |
| warm-up | 20261212T072116Z/diag124/warm-standard-4096 | 1 / 1 / 1 | 3 | 1 / 9 | 0 |
| warm-up | 20261212T072116Z/diag124/warm-standard-100000 | 1 / 1 / 1 | 18 | 1 / 49 | 0 |
| warm-up | 20261212T072116Z/diag124/edge-warm-2428-0 | 8 / 8 / 8 | 7 | 8 / 11 | 0 |
| warm-up | 20261212T072116Z/diag124/edge-warm-2436-0 | 8 / 8 / 8 | 4 | 8 / 12 | 0 |
| warm-up | 20261212T072116Z/diag124/edge-warm-2428-1 | 8 / 8 / 8 | 4 | 8 / 11 | 0 |
| warm-up | 20261212T072116Z/diag124/edge-warm-2436-1 | 8 / 8 / 8 | 4 | 8 / 12 | 0 |
| conditioning | 20261212T072116Z/diag124/recovery-before-0 | 2 / 2 / 2 | 5 | 2 / 11 | 0 |
| conditioning | 20261212T072116Z/diag124/recovery-before-1 | 2 / 2 / 2 | 4 | 2 / 11 | 0 |
| conditioning | 20261212T072116Z/diag124/recovery-before-2 | 2 / 2 / 2 | 4 | 2 / 11 | 0 |
| conditioning | 20261212T072116Z/diag124/recovery-before-3 | 2 / 2 / 2 | 4 | 2 / 11 | 0 |
| conditioning | 20261212T072116Z/diag124/recovery-before-4 | 2 / 2 / 2 | 4 | 2 / 11 | 0 |
| diagnostic | 20261212T072116Z/diag124/random-021 | 16 / 16 / 124 | 63 | 17 / 206 | 2 |
| warm-up | 20261212T072116Z/diag256/warm-standard-256 | 1 / 1 / 1 | 71 | 1 / 8 | 0 |
| warm-up | 20261212T072116Z/diag256/warm-standard-4096 | 1 / 1 / 1 | 3 | 1 / 9 | 0 |
| warm-up | 20261212T072116Z/diag256/warm-standard-100000 | 1 / 1 / 1 | 18 | 1 / 49 | 0 |
| warm-up | 20261212T072116Z/diag256/edge-warm-2428-0 | 8 / 8 / 8 | 7 | 8 / 11 | 0 |
| warm-up | 20261212T072116Z/diag256/edge-warm-2436-0 | 8 / 8 / 8 | 4 | 8 / 12 | 0 |
| warm-up | 20261212T072116Z/diag256/edge-warm-2428-1 | 8 / 8 / 8 | 4 | 8 / 11 | 0 |
| warm-up | 20261212T072116Z/diag256/edge-warm-2436-1 | 8 / 8 / 8 | 4 | 8 / 12 | 0 |
| conditioning | 20261212T072116Z/diag256/recovery-before-0 | 2 / 2 / 2 | 5 | 2 / 11 | 0 |
| conditioning | 20261212T072116Z/diag256/recovery-before-1 | 2 / 2 / 2 | 4 | 2 / 11 | 0 |
| conditioning | 20261212T072116Z/diag256/recovery-before-2 | 2 / 2 / 2 | 4 | 2 / 11 | 0 |
| conditioning | 20261212T072116Z/diag256/recovery-before-3 | 2 / 2 / 2 | 4 | 2 / 11 | 0 |
| conditioning | 20261212T072116Z/diag256/recovery-before-4 | 2 / 2 / 2 | 4 | 2 / 11 | 0 |
| conditioning | 20261212T072116Z/diag256/random-021 | 16 / 16 / 124 | 63 | 18 / 209 | 0 |
| conditioning | 20261212T072116Z/diag256/recovery-after-0 | 2 / 2 / 2 | 4 | 2 / 11 | 0 |
| conditioning | 20261212T072116Z/diag256/recovery-after-1 | 2 / 2 / 2 | 4 | 2 / 11 | 0 |
| conditioning | 20261212T072116Z/diag256/recovery-after-2 | 2 / 2 / 2 | 4 | 2 / 11 | 0 |
| conditioning | 20261212T072116Z/diag256/recovery-after-3 | 2 / 2 / 2 | 4 | 2 / 11 | 0 |
| conditioning | 20261212T072116Z/diag256/recovery-after-4 | 2 / 2 / 2 | 4 | 2 / 11 | 0 |
| diagnostic | 20261212T072116Z/diag256/endpoint-256-by-256 | 256 / 256 / 256 | 10 | 256 / 33 | 2 |
