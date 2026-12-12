#!/bin/bash
set -euo pipefail
cd /home/admin2/raon-experiments/20261211T194157Z
label=$1; image=$2; prior=$3; dependency=$4; trace=$5
py=/home/admin2/raon-vllm/runtime/bin/python
for i in $(seq 1 2700); do
  [[ -f $dependency ]] && systemctl is-active --quiet raon-vllm && curl -fsS --max-time 2 http://127.0.0.1:8000/health >/dev/null 2>&1 && break
  sleep 2
done
test -f "$dependency"
bash scripts/control.sh reserve "$label"
trap 'bash scripts/control.sh restore' EXIT
sudo -n systemctl stop "raon-context-guard-$prior.timer" || true
bash scripts/control.sh start "$image" "$label"
"$py" -u scripts/randomized.py warm "$label"
"$py" -u scripts/randomized.py neighbors "$label"
"$py" -u scripts/randomized.py confirm "$label"
"$py" -u scripts/capacity.py "$label"
trial=$("$py" -c "import json; print(json.load(open('random-incident.json'))['trial'])")
"$py" -u scripts/randomized.py screen "$label" --begin "$trial" --end "$((trial+1))"
if [[ $label == optbare ]]; then
  # The same 124-user overload and the same succeeding light draw as discovery.
  "$py" -u scripts/randomized.py screen "$label" --begin 21 --end 23
  "$py" -u scripts/randomized.py screen "$label" --begin 39 --end 40
fi
if [[ $trace == yes ]]; then "$py" -u scripts/randomized.py trace "$label"; fi
