#!/bin/bash
set -euo pipefail
cd /home/admin2/raon-experiments/20261211T221703Z
for i in $(seq 1 1200); do [[ -s logs/recurrent.state ]] && break; sleep 2; done
test -s logs/recurrent.state
python3 scripts/snapshot.py
base=raon-exp-base:20261211
winner=selective
if [[ -s results/recurrent/cliff-trace-+4-paired/summary.json ]] && grep -q '^SHORT_KERNEL_VALIDATION=' logs/short-validation.txt; then
  python3 scripts/kernel-families.py recurrent cliff-trace-+4-paired >logs/recurrent-kernels.txt
  python3 scripts/trace-tail.py reference selective recurrent >logs/recurrent-tail.txt
  python3 scripts/compare-tail.py reference selective recurrent >logs/recurrent-comparison.txt
  python3 scripts/guards.py selective recurrent >logs/recurrent-guards.txt
  if python3 - <<'PY'
import json,re
from pathlib import Path
read=lambda f:json.loads(Path(f).read_text())
out=read('comparison.json')
a,b=out['selective'],out['recurrent']
guards=read('guard-results.json')['recurrent']['checkpoint']
capacity=lambda n:int(re.search(r'GPU KV cache size: ([\d,]+)',Path('export-logs',n+'.log').read_text()).group(1).replace(',',''))
wins=(read('trace-tail.json')['recurrent']['short_scan_kernels']>0
      and b['tail_median_ms']+1<a['tail_median_ms']
      and b['groups']['above']['passed']==10
      and b['groups']['above']['p95']<=a['groups']['above']['p95']+.003
      and b['quality']['edge']['exact']==80
      and b['quality']['cache']['exact']>=out['reference']['quality']['cache']['exact']
      and capacity('recurrent')>=capacity('reference')
      and len(guards)==3 and all(x['cold_hits']==0 and x['warm_hits']==2432 and x['recall_correct_hit'] and x['recall_correct_cold'] for x in guards))
raise SystemExit(0 if wins else 1)
PY
  then
    base=raon-tail-short-base:probe1
    winner=recurrent
  fi
fi
echo "$winner" > selected-arm.txt
bash scripts/selective-phase.sh finalplain "$base" plain recurrent
