#!/bin/bash
set -euo pipefail
cd /home/admin2/raon-experiments/20261211T221703Z
label=$1
base=$2
mode=$3
prior=$4
D=(sudo -n env DOCKER_BUILDKIT=0 /home/admin2/raon-experiments/20261211T163218Z/bin/docker -H unix:///run/raon-exp.sock)
for i in $(seq 1 650); do [[ -s logs/$prior.state ]] && break; sleep 2; done
test -s "logs/$prior.state"
"${D[@]}" build --network=none --build-arg "BASE=$base" -t "raon-tail-$label:probe1" build/selective
export RAON_COMPILE_CONFIG='{"cudagraph_capture_sizes":[1,2,4,8,16,24,32,48,64,80,96,112,128,160,192,224,256]}'
bash scripts/arm.sh "$label" "raon-tail-$label:probe1" "$mode"
