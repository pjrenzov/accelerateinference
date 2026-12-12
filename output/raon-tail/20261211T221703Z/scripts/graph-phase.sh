#!/bin/bash
set -euo pipefail
cd /home/admin2/raon-experiments/20261211T221703Z
D=(sudo -n env DOCKER_BUILDKIT=0 /home/admin2/raon-experiments/20261211T163218Z/bin/docker -H unix:///run/raon-exp.sock)
for i in $(seq 1 700); do [[ -s logs/reference.state ]] && break; sleep 2; done
test -s results/reference/cliff-trace-+4-paired/summary.json
"${D[@]}" build --network=none --build-arg BASE=raon-exp-prof:20261211 -t raon-tail-graph-prof:probe1 build/graph
bash scripts/arm.sh graph raon-tail-graph-prof:probe1 trace
