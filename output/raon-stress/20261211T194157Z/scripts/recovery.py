"""Precondition a light burst, replay severe overload, then observe consecutive recovery probes."""
import asyncio, json
from pathlib import Path
import aiohttp
import workload as w

async def run(image):
    root=w.ROOT
    cases=json.loads((root/'random-manifest.json').read_text())
    cal=json.loads((root/'tokenizer-calibration.json').read_text());w.WORDS=cal['words']
    key=next(l.split('=',1)[1].strip().strip('"').strip("'") for l in Path('/home/admin2/raon-vllm/server.env').read_text().splitlines() if l.startswith('VLLM_API_KEY='))
    async with aiohttp.ClientSession(headers={'Authorization':'Bearer '+key},connector=aiohttp.TCPConnector(limit=280)) as s:
        c=w.Client(s,image,cal);light=cases[22]['lengths'];heavy=cases[21]['lengths']
        for i in range(5):await c.stage(f'recovery-before-{i}',max(light),len(light),lengths=light,timeout=60)
        overload=await c.stage('random-021',max(heavy),len(heavy),lengths=heavy,timeout=60)
        stages=[]
        for i in range(10):
            p=await c.stage(f'recovery-after-{i}',max(light),len(light),lengths=light,timeout=60)
            stages.append(dict(n=i,p95=p['p95'],passed=p['pass'],start_after_last_overload_response_s=p['start']-overload['end'],all_responses_finished_s=p['end']-overload['end']))
            if len(stages)>=5 and all(x['passed'] for x in stages[-3:]):break
        await c.stage('endpoint-256-by-256',256,256,timeout=60)
        w.dump(root/f'{image}-recovery.json',dict(probes=stages,heavy_completed=overload['completed'],heavy_timeouts=overload['timeouts']))
if __name__=='__main__':
    import sys
    asyncio.run(run(sys.argv[1]))
