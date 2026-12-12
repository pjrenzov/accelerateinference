#!/bin/bash
set -euo pipefail
cd /home/admin2/raon-experiments/20261211T194157Z
py=/home/admin2/raon-vllm/runtime/bin/python
for i in $(seq 1 2700); do
  [[ -s optcheck-kernels.json ]] && break
  sleep 2
done
test -s optcheck-kernels.json
"$py" scripts/kernel-families.py optcheck
"$py" scripts/analyze-confirm.py plaincheck randomprof optcheck
"$py" scripts/reading-accuracy.py plaincheck randomprof optcheck
"$py" - <<'PY'
import json
result=json.load(open('matched-confirm.json'))['arms']
tested=result['optcheck']['pooled'];stock=result['plaincheck']['pooled']
scores=json.load(open('reading-accuracy.json'))
print('kernel replay',tested,'plain replay',stock,flush=True)
if tested['complete']!=tested['n'] or tested['p95']>1.05 or tested['p95']>=stock['p95']:
    raise SystemExit('candidate needs further optimization')
if scores['optcheck']['prompts_exact'] < scores['plaincheck']['prompts_exact']:
    raise SystemExit('candidate needs further correctness investigation')
PY
bash scripts/build-arm.sh dense-prefill raon-exp-base:20261211 raon-dense-base:a100-v1
bash scripts/confirm-arm.sh optbare raon-dense-base:a100-v1 optcheck optcheck-kernels.json no
