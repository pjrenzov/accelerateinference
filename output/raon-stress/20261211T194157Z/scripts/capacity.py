"""Re-run a fixed mix at nested user counts to locate adjacent stable loads."""
import asyncio
import json
from pathlib import Path
import random
import aiohttp
import workload as w

async def main(image):
    root = w.ROOT
    manifest = json.loads((root / 'random-manifest.json').read_text())
    config = json.loads((root / 'random-incident.json').read_text())
    t = manifest[config['trial']]
    assert not t['shared']
    lengths = list(t['lengths'])
    cache = json.loads((root / 'tokenizer-calibration.json').read_text())
    w.WORDS = cache['words']
    key = next(l.split('=',1)[1].strip().strip('"').strip("'") for l in Path('/home/admin2/raon-vllm/server.env').read_text().splitlines() if l.startswith('VLLM_API_KEY='))
    rng = random.Random(127719 + t['trial'])
    all_lengths = lengths + rng.choices(lengths, k=256-len(lengths))
    center = len(lengths)
    async with aiohttp.ClientSession(headers={'Authorization':'Bearer '+key},connector=aiohttp.TCPConnector(limit=280)) as session:
        client = w.Client(session, image, cache)
        async def check(users):
            values = []
            for rep in range(5):
                # All arms execute identical synthetic text at this user count.
                s = await client.stage(f'capacity-{users:03}-{rep}', max(all_lengths[:users]), users,
                                       lengths=all_lengths[:users], timeout=60)
                values.append(s['pass'])
            return sum(values)
        points = {}
        for u in range(max(1,center-3),min(256,center+3)+1):
            points[u] = await check(u)
        while min(points)>1 and not any(v==5 for v in points.values()):
            u=min(points)-1
            points[u] = await check(u)
        while max(points)<min(256,center+12) and not any(v==0 for v in points.values()):
            u=max(points)+1
            points[u] = await check(u)
        w.dump(root / f'{image}-capacity.json', dict(trial=t['trial'],users_passing_of_five=points,lengths=all_lengths[:max(points)]))

if __name__=='__main__':
    import sys
    asyncio.run(main(sys.argv[1]))
    import edges
    asyncio.run(edges.run(sys.argv[1]))
