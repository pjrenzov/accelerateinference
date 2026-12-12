"""Probe an observed shared-prefill batch near its scheduling and state-page limits."""
import asyncio, json
from pathlib import Path
import aiohttp
import workload as w

async def run(image):
    root=w.ROOT; cfg=json.loads((root/'random-incident.json').read_text())
    cases=json.loads((root/'random-manifest.json').read_text())
    if cfg['trial']!=28:
        return
    lengths=cases[28]['lengths']
    cal=json.loads((root/'tokenizer-calibration.json').read_text());w.WORDS=cal['words']
    key=next(l.split('=',1)[1].strip().strip('"').strip("'") for l in Path('/home/admin2/raon-vllm/server.env').read_text().splitlines() if l.startswith('VLLM_API_KEY='))
    async with aiohttp.ClientSession(headers={'Authorization':'Bearer '+key},connector=aiohttp.TCPConnector(limit=280)) as s:
        client=w.Client(s,image,cal)
        if image=='edgebase':
            # This return arm starts fresh. Exercise both shapes before timing.
            for rep in range(2):
                for n in (2428,2436):
                    lens=lengths[:7]+[n]
                    await client.stage(f'edge-warm-{n}-{rep}',n,8,lengths=lens,timeout=90)
        for users,edge in [(8,2432),(8,4096-lengths[6]-6),(10,4096-lengths[8]-8)]:
            for rep in range(5):
                for offset in ((-4,4) if rep%2==0 else (4,-4)):
                    lens=lengths[:users-1]+[edge+offset]
                    name=f'edge-{users}-{edge}-{offset:+d}-{rep}'
                    await client.stage(name,max(lens),users,lengths=lens,timeout=60,matched_prompt=f"edgepair/{users}/{edge}/{rep}")

    if image=='edgebase':
        import recovery
        await recovery.run(image)

if __name__=='__main__':
    import sys
    asyncio.run(run(sys.argv[1]))

async def capture_cliff(client, trial):
    # The tagged last request reveals the exact split across scheduler steps.
    for off in (-4,4):
        lens=trial['lengths'][:7]+[2432+off]
        name=f'cliff-trace-{off:+d}-paired'
        await client.stage(name,max(lens),8,lengths=lens,timeout=90,trace=True,
                           trace_index=7,matched_prompt='edgepair/8/2432/trace')
