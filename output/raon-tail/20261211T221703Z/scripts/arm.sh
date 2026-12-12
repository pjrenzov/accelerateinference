#!/bin/bash
set -euo pipefail
cd /home/admin2/raon-experiments/20261211T221703Z
label=$1;image=$2;trace=$3
bash scripts/control.sh daemon
for i in $(seq 1 300); do
  if systemctl is-active --quiet raon-vllm && curl -fsS --max-time 2 http://127.0.0.1:8000/health >/dev/null 2>&1; then break; fi
  sleep 2
done
bash scripts/control.sh reserve "$label"
restore() {
  bash scripts/control.sh restore
  sudo -n systemctl stop "raon-tail-guard-$label.timer"
}
trap restore EXIT
bash scripts/control.sh start "$image" "$label"
/home/admin2/raon-vllm/runtime/bin/python -u scripts/replay.py "$label" "$trace"
if [[ "$label" == recurrent ]]; then
  d=(sudo -n /home/admin2/raon-experiments/20261211T163218Z/bin/docker -H unix:///run/raon-exp.sock)
  "${d[@]}" cp scripts/validate-short.py raon-tail-test:/tmp/validate-short.py
  "${d[@]}" exec raon-tail-test python /tmp/validate-short.py >logs/short-validation.txt 2>&1
fi
