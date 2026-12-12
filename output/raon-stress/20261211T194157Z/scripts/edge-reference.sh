#!/bin/bash
set -euo pipefail
cd /home/admin2/raon-experiments/20261211T194157Z
prior=$1; dependency=$2
py=/home/admin2/raon-vllm/runtime/bin/python
for i in $(seq 1 1800); do
  [[ -s $dependency ]] && systemctl is-active --quiet raon-vllm && curl -fsS --max-time 2 http://127.0.0.1:8000/health >/dev/null 2>&1 && break
  sleep 2
done
test -s "$dependency"
bash scripts/control.sh reserve edgebase
trap 'bash scripts/control.sh restore' EXIT
sudo -n systemctl stop "raon-context-guard-$prior.timer" || true
bash scripts/control.sh start raon-exp-prof:20261211 edgebase
"$py" -u scripts/randomized.py warm edgebase
"$py" -u scripts/edges.py edgebase
"$py" -u scripts/randomized.py trace edgebase
for off in -4 +4; do "$py" -u scripts/kernel-families.py edgebase "cliff-trace-$off-paired"; done
