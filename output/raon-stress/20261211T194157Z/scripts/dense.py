"""Run every integer concurrency level in order, resuming at the first unfinished cell."""
import asyncio,argparse,datetime,json,os,shutil,sys,time
from pathlib import Path
import aiohttp
import workload as w
R=w.ROOT
def read(p):return json.loads(p.read_text())
async def main(a):
    cal=read(R/'tokenizer-calibration.json');w.WORDS=cal['words']
    key=next(l.split('=',1)[1].strip().strip('"').strip("'") for l in Path('/home/admin2/raon-vllm/server.env').read_text().splitlines() if l.startswith('VLLM_API_KEY='))
    state=R/'dense-state';state.mkdir(exist_ok=True)
    async with aiohttp.ClientSession(headers={'Authorization':'Bearer '+key},connector=aiohttp.TCPConnector(limit=280),read_bufsize=131072) as sess:
        c=w.Client(sess,a.image,cal)
        dest=R/'results'/a.image
        # Warm each restarted replica. A new tag forces actual execution even on resume.
        for n in [256,4096,100000]:
            await c.stage(f'warm-{a.window}-{n}',n,1,timeout=360)
        total=len(w.LENGTHS)*256
        for bucket,n in enumerate(w.LENGTHS):
            for u in range(1,257):
                tag=f'full-{n}-{u:03d}'
                if (dest/tag/'summary.json').exists():continue
                if time.time()+400>=a.until: print('END_WINDOW',flush=True);return
                if shutil.disk_usage(R).free<10*2**30:raise RuntimeError('Storage reserve reached; transfer and verify before continuing')
                s=await c.stage(tag,n,u,timeout=120 if u==1 else 60)
                p=state/(a.image+'.tmp');w.dump(p,dict(updated=time.time(),completed=bucket*256+u,total=total,last=tag,summary=s));p.replace(state/(a.image+'.json'))
        (state/(a.image+'.complete')).write_text(str(time.time()))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('image');p.add_argument('window');p.add_argument('until',type=float);asyncio.run(main(p.parse_args()))
