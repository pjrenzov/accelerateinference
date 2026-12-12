#!/bin/bash
set -euo pipefail
cd /home/admin2/raon-experiments/20261211T163218Z
RESTORE_UNIT=raon-dec11-final-restore bash scripts/server.sh reserve
sudo -n systemctl stop raon-dec11-restore.timer
trap 'bash scripts/server.sh restore' EXIT
bash scripts/server.sh start prof "$1" "$2"
/home/admin2/raon-vllm/runtime/bin/python scripts/mitigate.py "$1"
