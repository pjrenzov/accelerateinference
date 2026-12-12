#!/bin/bash
set -euo pipefail
cd /home/admin2/raon-experiments/20261211T194157Z
py=/home/admin2/raon-vllm/runtime/bin/python
if [[ -s optrecover-recovery.json && -s logs/optrecover.state ]]; then exit 0; fi
for i in $(seq 1 360); do
  systemctl is-active --quiet raon-vllm && curl -fsS --max-time 2 http://127.0.0.1:8000/health >/dev/null 2>&1 && break
  sleep 2
done
bash scripts/control.sh reserve optrecover
trap 'bash scripts/control.sh restore' EXIT
sudo -n systemctl stop raon-context-guard-edgebase.timer || true
bash scripts/control.sh start raon-dense-prof:a100-v1 optrecover
"$py" -u scripts/randomized.py warm optrecover
"$py" -u scripts/recovery.py optrecover
