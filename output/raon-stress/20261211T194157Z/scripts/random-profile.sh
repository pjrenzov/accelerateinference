#!/bin/bash
set -euo pipefail
cd /home/admin2/raon-experiments/20261211T194157Z
py=/home/admin2/raon-vllm/runtime/bin/python
for i in $(seq 1 1200); do
  [[ -f results/standard/random-049/summary.json ]] && systemctl is-active --quiet raon-vllm && curl -fsS --max-time 2 http://127.0.0.1:8000/health >/dev/null 2>&1 && break
  sleep 2
done
test -f results/standard/random-049/summary.json
bash scripts/control.sh reserve randomprof
trap 'bash scripts/control.sh restore' EXIT
sudo -n systemctl stop raon-context-guard-standard.timer || true
bash scripts/control.sh start raon-exp-prof:20261211 randomprof
"$py" -u scripts/randomized.py screen randomprof --end 50
"$py" -u scripts/choose.py
"$py" -u scripts/randomized.py neighbors randomprof
"$py" -u scripts/randomized.py confirm randomprof
"$py" -u scripts/randomized.py trace randomprof
