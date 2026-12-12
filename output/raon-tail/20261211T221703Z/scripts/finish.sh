#!/bin/bash
set -euo pipefail
cd /home/admin2/raon-experiments/20261211T221703Z
for n in $(seq 1 1200); do [[ -s logs/finalplain.state ]] && break; sleep 2; done
test -s results/finalplain/width-193-2/summary.json
for n in $(seq 1 300); do
  if systemctl is-active --quiet raon-vllm && curl -fsS --max-time 2 http://127.0.0.1:8000/health >/dev/null 2>&1; then break; fi
  sleep 2
done
python3 scripts/verify-restore.py
D=(sudo -n /home/admin2/raon-experiments/20261211T163218Z/bin/docker -H unix:///run/raon-exp.sock)
winner=$(cat selected-arm.txt)
declare -A imgs=([base]=raon-exp-base:20261211 [final]=raon-tail-finalplain:probe1 [profiled]="raon-tail-$winner:probe1")
mkdir -p diagnosis
for arm in base final profiled; do
  "${D[@]}" run --rm --network=none --read-only --entrypoint python -v "$PWD/scripts/marlin-identity.py:/tmp/identity.py:ro" "${imgs[$arm]}" -B /tmp/identity.py >"diagnosis/marlin-$arm.json"
  "${D[@]}" image inspect --format '{{json .RootFS.Layers}}' "${imgs[$arm]}" >"diagnosis/layers-$arm.json"
done
cmp diagnosis/marlin-base.json diagnosis/marlin-final.json
cmp diagnosis/marlin-base.json diagnosis/marlin-profiled.json
"${D[@]}" image ls --no-trunc --format '{{.Repository}}:{{.Tag}} {{.ID}}' | grep -E '^raon-(exp-(base|prof)|tail-)' > image-ids.txt
nvidia-smi --query-gpu=name,uuid,memory.total,driver_version --format=csv > gpu-inventory.txt
python3 scripts/snapshot.py
sudo -n systemctl stop raon-tail-docker.service
systemctl is-active --quiet raon-vllm
if systemctl list-timers --no-legend --all | grep -q raon-tail-guard; then exit 2; fi
date -u +%FT%TZ > cleanup-utc.txt
