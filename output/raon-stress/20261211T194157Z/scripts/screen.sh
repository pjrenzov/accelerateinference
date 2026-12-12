#!/bin/bash
set -euo pipefail
cd /home/admin2/raon-experiments/20261211T194157Z
label=$1; image=$2; prior=$3; end=$4; begin=${5:-0}
for i in $(seq 1 360); do
 if systemctl is-active --quiet raon-vllm && curl -fsS --max-time 2 http://127.0.0.1:8000/health >/dev/null 2>&1; then break; fi
 sleep 2
done
bash scripts/control.sh reserve "$label"
trap 'bash scripts/control.sh restore' EXIT
sudo -n systemctl stop "raon-context-guard-$prior.timer" || true
bash scripts/control.sh start "$image" "$label"
/home/admin2/raon-vllm/runtime/bin/python -u scripts/randomized.py screen "$label" --begin "$begin" --end "$end"
