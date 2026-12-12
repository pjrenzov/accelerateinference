#!/bin/bash
set -euo pipefail
cd /home/admin2/raon-experiments/20261211T194157Z
py=/home/admin2/raon-vllm/runtime/bin/python
test -s edgebase-cliff-trace-+4-paired-families.json
test -s logs/edgebase.state
bash scripts/recovery-phase.sh >logs/opt-recovery.txt 2>&1
python3 scripts/verify-restore.py
sudo -n systemctl stop raon-context-guard-optrecover.timer
# All GPU stages have ended and the authenticated production stream succeeded.
touch measurement-finished
python3 scripts/snapshot.py
sudo -n systemctl stop raon-context-docker.service
{
  systemctl is-active raon-vllm
  systemctl is-enabled raon-vllm
  systemctl is-active raon-context-docker.service || true
  systemctl list-timers --all 'raon-context-guard-*' --no-pager
  df -h .
  date -u
} >cleanup.txt
