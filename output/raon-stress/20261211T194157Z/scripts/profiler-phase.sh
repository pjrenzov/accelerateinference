#!/bin/bash
set -euo pipefail
R=/home/admin2/raon-experiments/20261211T194157Z
P=/home/admin2/raon-vllm/runtime/bin/python
cd "$R"
test -s results/baseline/shared-100000-16/summary.json
test "$(find results/baseline -path '*/grid-*/summary.json' | wc -l)" -eq 81
for i in $(seq 1 300); do
  if systemctl is-active --quiet raon-vllm && curl -fsS --max-time 2 http://127.0.0.1:8000/health >/dev/null 2>&1; then break; fi
  sleep 2
done
bash scripts/control.sh reserve profiler
trap 'bash scripts/control.sh restore' EXIT
sudo -n systemctl stop raon-context-guard-baseline2.timer
# Take an early diagnostic in a separate worker so Kineto cannot perturb
# the later matched grid. Each completed grid arm starts with its own fresh worker.
bash scripts/control.sh start raon-exp-prof:20261211 discovery
"$P" -u scripts/workload.py one discovery --tag cold-256 --length 256 --timeout 360
"$P" -u scripts/workload.py one discovery --tag warm-8192 --length 8192 --timeout 240
"$P" -u scripts/workload.py one discovery --tag kernel-capture --length 8192 --output 2 --timeout 240 --trace
PYTHONPATH=scripts "$P" -c 'from incident import summarize_kernels; summarize_kernels("discovery")'
bash scripts/control.sh stop
bash scripts/control.sh start raon-exp-prof:20261211 profiler
"$P" -u scripts/workload.py sweep profiler >logs/profiler-sweep.txt 2>&1
"$P" -u scripts/incident.py profiler --choose >logs/profiler-incident.txt 2>&1
