#!/bin/bash
set -euo pipefail
cd /home/admin2/raon-experiments/20261211T194157Z
label=$1; image=$2; prior=$3
for i in $(seq 1 300); do
 if systemctl is-active --quiet raon-vllm && curl -fsS --max-time 2 http://127.0.0.1:8000/health >/dev/null 2>&1; then break; fi
 sleep 2
done
bash scripts/control.sh reserve "$label"
trap 'bash scripts/control.sh restore' EXIT
sudo -n systemctl stop "raon-context-guard-$prior.timer"
bash scripts/control.sh start "$image" "$label"
P=/home/admin2/raon-vllm/runtime/bin/python
"$P" -u scripts/workload.py one "$label" --tag cold-256 --length 256 --timeout 360
"$P" -u scripts/incident.py "$label"
