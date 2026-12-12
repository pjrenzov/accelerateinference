#!/bin/bash
set -euo pipefail
cd /home/admin2/raon-experiments/20261211T194157Z
py=/home/admin2/raon-vllm/runtime/bin/python
for i in $(seq 1 1800); do
  [[ -s randomprof-kernels.json ]] && break
  sleep 2
done
test -s randomprof-kernels.json
"$py" scripts/kernel-families.py randomprof
"$py" - <<'PY'
import json
from pathlib import Path
rows=json.loads(Path('randomprof-families.json').read_text())
target=json.loads(Path('random-incident.json').read_text())
prefill=[r for r in rows if r['prefill_tokens']>=256]
assert prefill, "capture did not cover prefill"
dense=sum(r['families'].get('Marlin dense',0) for r in prefill)
total=sum(r['sum_us'] for r in prefill)
share=dense/total
limit=max(.10,1-1/target['base_p95'])
print(f'Marlin dense share in traced prefills: {share:.3f}; minimum to investigate: {limit:.3f}', flush=True)
if share<limit:
    raise SystemExit('Captured dense GEMMs do not justify this optimization')
PY
bash scripts/build-arm.sh dense-prefill raon-exp-prof:20261211 raon-dense-prof:a100-v1
bash scripts/confirm-arm.sh optcheck raon-dense-prof:a100-v1 plaincheck plaincheck-capacity.json yes
