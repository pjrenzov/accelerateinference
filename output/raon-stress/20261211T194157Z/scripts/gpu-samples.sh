#!/bin/bash
set -euo pipefail
cd /home/admin2/raon-experiments/20261211T194157Z
while [[ ! -e measurement-finished ]]; do
  nvidia-smi --query-gpu=timestamp,uuid,utilization.gpu,utilization.memory,memory.used,temperature.gpu,power.draw,clocks.current.sm,clocks.current.memory --format=csv,noheader,nounits
  sleep 2
done
