"""Run only archived warm-ups, workload conditioning and requested bursts on loopback."""
import asyncio
import importlib.util
import json
import statistics
import sys
from pathlib import Path

import aiohttp

root = Path(__file__).resolve().parents[1]
private = root / 'private'
history = Path.home() / 'raon-experiments'
label = sys.argv[1]
tail = label in ('monitor','diag97','diag193')
archive = history / ('20261211T221703Z' if tail else '20261211T194157Z')
arm = 'stockplain' if tail else 'edgebase'
source = archive/'results'/arm
spec = importlib.util.spec_from_file_location('workload',archive/'scripts/workload.py')
w = importlib.util.module_from_spec(spec)
spec.loader.exec_module(w)
w.ROOT = private
read = lambda p: json.loads(p.read_text())
cal = read(archive/'tokenizer-calibration.json')
w.WORDS = cal['words']
assert not (private/'results'/label).exists()
def representative(width):
    paths = list((private/'results/monitor').glob(f'width-{width}-*/summary.json'))
    stats = [read(p) for p in paths]
    middle = statistics.median(s['p95'] for s in stats)
    failing = [s for s in stats if s['p95']>1]
    return min(failing or stats,key=lambda s:abs(s['p95']-middle))['tag']

async def run():
    token = next(l.split('=',1)[1].strip().strip('"').strip("'") for l in (Path.home()/'raon-vllm/server.env').read_text().splitlines() if l.startswith('VLLM_API_KEY='))
    async with aiohttp.ClientSession(headers={'Authorization':'Bearer '+token},connector=aiohttp.TCPConnector(limit=280)) as session:
        client = w.Client(session,label,cal)
        async def stage(tag,index=None):
            s = read(source/tag/'summary.json')
            plan = read(source/tag/'plan.json')
            assert s['mode']=='private'
            seed = f'raon-sweep-v1/{tag}/0'
            for i,row in enumerate(plan):
                assert i==row['index'] and row['max_tokens']==s['output_limit']
                assert w.digest(w.make_text(f'{seed}/{i}',row['target'],cal['overhead']))==row['sha256']
            marker_dir = private/'data'/label/'db'
            try:
                result = await client.stage(tag,s['context'],len(plan),lengths=[p['target'] for p in plan],limit=s['output_limit'],timeout=s['deadline_s'],trace=index is not None,trace_index=index or 0)
                actual = read(private/'results'/label/tag/'plan.json')
                assert all(x['sha256']==y['sha256'] for x,y in zip(actual,plan))
                return result
            finally:
                for marker in marker_dir.glob('diagnostic-rpfeed*'):
                    marker.unlink(missing_ok=True)
        for n in [256,4096,100000]:
            await stage(f'warm-standard-{n}')
        if tail:
            for n in [2428,2436]:
                await stage(f'edge-warm-{n}')
            target = None if label=='monitor' else representative(int(label[4:]))
            for width in (41,97,193):
                for i in range(3):
                    tag = f'width-{width}-{i}'
                    if tag==target:
                        # Use the first late prefill of a high-index scheduled member.
                        import sqlite3
                        db = sqlite3.connect((private/'snapshots/monitor.sqlite').as_uri()+'?immutable=1',uri=True)
                        plan = read(source/tag/'plan.json')
                        gate = read(private/'results/monitor'/tag/'summary.json')['start']
                        choices=[]
                        for p in plan:
                            at = db.execute("SELECT min(ts) FROM event WHERE kind='member' AND req=? AND json_extract(payload,'$.prefill')>0",(p['id'],)).fetchone()[0]
                            if at and at-gate*1000>1000:choices.append((at,p['index']))
                        index = max(choices)[1] if choices else len(plan)-1
                        await stage(tag,index)
                        return
                    await stage(tag)
        else:
            for rep in range(2):
                for n in [2428,2436]:
                    await stage(f'edge-warm-{n}-{rep}')
            for i in range(5):
                await stage(f'recovery-before-{i}')
            await stage('random-021',1 if label=='diag124' else None)
            if label=='diag256':
                for i in range(5):
                    await stage(f'recovery-after-{i}')
                await stage('endpoint-256-by-256',220)
asyncio.run(run())
