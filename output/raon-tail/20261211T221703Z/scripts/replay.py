import asyncio,json,sys
from pathlib import Path
import aiohttp
import workload as w

async def run(arm, deep):
    root=w.ROOT
    cal=json.loads((root/'tokenizer-calibration.json').read_text());w.WORDS=cal['words']
    t=json.loads((root/'random-manifest.json').read_text())[28]
    key=next(l.split('=',1)[1].strip().strip('"').strip("'") for l in Path('/home/admin2/raon-vllm/server.env').read_text().splitlines() if l.startswith('VLLM_API_KEY='))
    async with aiohttp.ClientSession(headers={'Authorization':'Bearer '+key},connector=aiohttp.TCPConnector(limit=32)) as sess:
        c=w.Client(sess,arm,cal)
        for n in [256,4096,100000]:
            await c.stage(f'warm-standard-{n}',n,1,timeout=600)
        for n in [2428,2436]:
            lens=t['lengths'][:7]+[n]
            await c.stage(f'edge-warm-{n}',n,8,lengths=lens,timeout=180)
        for rep in range(10):
            for off in ((-4,4) if rep%2==0 else (4,-4)):
                n=2432+off;lens=t['lengths'][:7]+[n]
                await c.stage(f'edge-8-2432-{off:+d}-{rep}',n,8,lengths=lens,timeout=90,matched_prompt=f'edgepair/8/2432/{rep}')
        for rep in range(5):
            for off in (-4,4):
                n=2432+off;lens=t['lengths'][:7]+[n]
                await c.stage(f'quality-edge-{off:+d}-{rep}',n,8,lengths=lens,limit=32,timeout=90)
        for rep in range(5):
            await c.stage(f'confirm-{rep:02d}',max(t['lengths']),10,lengths=t['lengths'],timeout=90)
        for rep in range(3):
            shared=f'tail-prefix-{rep}'
            await c.stage(f'prime-cache-{rep}',3500,1,shared=shared,limit=8)
            await c.stage(f'quality-cache-{rep}',3500,1,shared=shared,limit=32)
        if deep:
            for off in (-4,4):
                n=2432+off;lens=t['lengths'][:7]+[n]
                await c.stage(f'cliff-trace-{off:+d}-paired',n,8,lengths=lens,timeout=120,trace=True,trace_index=7,matched_prompt='edgepair/8/2432/trace')
        # Replaying the exact same prompt forces a reuse of the 2,432-token state
        # checkpoint with only four uncached tokens on its final prefill step.
        for rep in range(3):
            for condition in ('cold','hit'):
                await c.stage(f'cache-tail-{condition}-{rep}',2436,1,limit=32,
                              timeout=120,matched_prompt=f'cache-tail-pair/{rep}')
    if arm in ('stockplain','finalplain','graphplain'):
        # Between-bucket decode widths check the cost of padding when capture
        # buckets are thinned. A separate client can really dispatch 193 requests.
        async with aiohttp.ClientSession(headers={'Authorization':'Bearer '+key},connector=aiohttp.TCPConnector(limit=256)) as sess:
            c=w.Client(sess,arm,cal)
            for width in (41,97,193):
                for rep in range(3):
                    await c.stage(f'width-{width}-{rep}',256,width,limit=16,timeout=180)
if __name__=='__main__':asyncio.run(run(sys.argv[1],sys.argv[2]=='trace'))
