#!/bin/bash
set -euo pipefail
R=/home/admin2/raon-experiments/20261211T163218Z
cd "$R"
P=/home/admin2/raon-vllm/runtime/bin/python
bash scripts/server.sh reserve
trap 'bash scripts/server.sh restore' EXIT
for pair in 'base smoke-base' 'prof smoke-prof'; do
  read -r img label <<< "$pair"
  bash scripts/server.sh start "$img" "$label"
  "$P" scripts/bench.py "$label" smoke 1 1
  if [[ $img = prof ]]; then
    "$P" scripts/bench.py "$label" kernel-smoke 1 1 --mode diagnostic --capture
    "$P" - <<'PY'
import sqlite3,zlib,json
db=sqlite3.connect('data/smoke-prof/db/profiling.sqlite')
counts=[sum(row['kind']=='kernel' for row in json.loads(zlib.decompress(blob))) for blob, in db.execute('select compressed from capture_raw')]
print('Kernel smoke counts per captured forward',counts,flush=True)
PY
  fi
  bash scripts/server.sh stop
done
for pair in 'base baseline' 'prof profile'; do
  read -r img label <<< "$pair"
  bash scripts/server.sh start "$img" "$label"
  "$P" scripts/ramp.py "$label"
  bash scripts/server.sh stop
done
