# Raon A100 experiments

| Experiment | Results and evidence |
|---|---|
| Initial vLLM baseline, profiler overhead and overload recovery | [Report](raon-a100/20261211T163218Z/RESULTS.md) |
| Randomized stress sweep and resident-BF16 comparison | [Report](raon-stress/20261211T194157Z/RESULTS.md) |
| Four-token tail, selective CUDA graphs and fused recurrent attention | [Report](raon-tail/20261211T221703Z/RESULTS.md) · [Method](raon-tail/20261211T221703Z/METHOD.md) |

Each run includes its benchmark scripts, raw measurements and profiler databases. For the four-token tail, compare the uninstrumented stockplain and finalplain request records under results. The corresponding GPU traces are under traces/reference and traces/recurrent. The tested image recipes and kernel patch are under build.
