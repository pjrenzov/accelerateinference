"""Replay the exact same failing and burst plans on a fresh server after one change."""
import json,sys,subprocess
from pathlib import Path
R=Path(__file__).resolve().parent.parent
img=sys.argv[1]
def replay(stage,mode=None):
    src=R/'results/profile'/stage
    s=json.loads((src/'summary.json').read_text())
    plan=json.loads((src/'plan.json').read_text())
    args=[sys.executable,str(R/'scripts/bench.py'),img,stage,str(s['rate']),str(s['n'])]
    if stage.startswith('burst'):
        args+=['--low',str(plan[0]['rate']),'--leading',str(sum(p['phase']=='before' for p in plan)),'--heavy',str(sum(p['phase']=='overload' for p in plan))]
    if mode: args+=['--mode',mode]
    subprocess.run(args,check=True)
    assert (R/'results'/img/stage/'plan.json').read_bytes()==(src/'plan.json').read_bytes()
for stage in ['cold-unloaded','warmup','unloaded']: replay(stage)
b=json.loads((R/'results/profile/boundary.json').read_text()); rate=b['fail']
stages=sorted(f.parent.name for f in (R/'results/profile').glob('short-*/summary.json') if json.loads(f.read_text())['rate']==rate)
for stage in stages: replay(stage)
replay('burst-clean')
# Once the original failing schedule and recovery burst have completed, test the
# next matched load while the experiment still has time for restoration/export.
import datetime,time
cutoff=datetime.datetime(2026,12,11,19,15,tzinfo=datetime.timezone.utc).timestamp()
fixed=all(json.loads((R/'results'/img/s/'summary.json').read_text())['passed'] for s in stages)
if fixed and cutoff-time.time()>420:
    for stage in ['short-0p5-r1','short-0p5-r2']: replay(stage)
    halves=[json.loads((R/'results'/img/f'short-0p5-r{i}'/'summary.json').read_text())['passed'] for i in [1,2]]
    if cutoff-time.time()>365 and (all(halves) or not any(halves)):
        rate=.5625 if all(halves) else .375
        for repeat in [1,2]:
            stage=f'short-{rate:g}-r{repeat}'.replace('.','p')
            if (R/'results/profile'/stage/'summary.json').exists():replay(stage)
            else:subprocess.run([sys.executable,str(R/'scripts/bench.py'),img,stage,str(rate),'48'],check=True)
