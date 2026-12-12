"""A closed burst of independent synthetic chats. Fixed loopback benchmark only."""
import argparse, asyncio, gzip, hashlib, json, math, random, re, sqlite3, statistics, time
from pathlib import Path
import aiohttp, numpy as np
ROOT=Path(__file__).resolve().parents[1]
URL="http://127.0.0.1:18001"
LENGTHS=[256,1024,2048,4096,8192,16384,32768,65536,100000]
USERS=[1,2,4,8,16,32,64,128,256]
WORDS="red blue green black white gold pink small long dark hard soft west east north south stone water light paper road wood tree grass dog cat sun air bird car desk ice star boat sea".split()
def dump(p,data):
    tmp=p.with_name(p.name+'.tmp');tmp.write_text(json.dumps(data,indent=2));tmp.replace(p)
def digest(text):return hashlib.sha256(text.encode()).hexdigest()
def quant(values,level):return float(np.percentile(values,level)) if values else None
def template(msg):return [{"role":"user","content":msg}]
def make_text(seed,length,overhead,shared=None):
    count,odd=divmod(length-overhead,2)
    common=count*7//8 if shared else 0
    def readings(key,n):
        return random.Random(key).choices(WORDS,k=n)
    values=(readings(shared,common) if common else [])+readings(seed,count-common)
    return ' '.join(values)+'. Repeat the first eight readings.'+(' !' if odd else '')
def calibrate():
    from transformers import AutoTokenizer
    t=AutoTokenizer.from_pretrained('/home/admin2/raon-vllm/Raon-1-mini',trust_remote_code=True,local_files_only=True)
    def count(text):
        x=t.apply_chat_template(template(text),add_generation_prompt=True,enable_thinking=False,tokenize=True)
        return len(x['input_ids'] if hasattr(x,'keys') else x)
    global WORDS
    WORDS=[str(i) for i in range(100,1000) if len(t.encode(str(i),add_special_tokens=False))==1]
    overhead=count('123. Repeat the first eight readings.')-2
    for n in LENGTHS:
        measured=count(make_text('cal',n,overhead))
        assert measured==n,(n,measured)
    dump(ROOT/'tokenizer-calibration.json',dict(words=WORDS,overhead=overhead,lengths=LENGTHS))
def metrics(text):
    out={}
    for l in text.splitlines():
        if not l.startswith('vllm:'):continue
        k=re.split(r'[{ ]',l,1)[0]
        if k.endswith(('_created','_bucket')):continue
        try:v=float(l.rsplit(' ',1)[-1])
        except ValueError:continue
        if math.isfinite(v):out[k]=out.get(k,0)+v
    return out
class Client:
    def __init__(self,session,image,cal):
        self.s=session;self.image=image;self.cal=cal
    async def observation(self):
        async with self.s.get(URL+'/metrics',timeout=aiohttp.ClientTimeout(total=15)) as r:
            r.raise_for_status();return await r.text()
    async def stage(self,tag,length,users,*,rep=0,limit=8,timeout=75,mode='private',shared=None,trace=False,lengths=None,trace_index=0,matched_prompt=None):
        folder=ROOT/'results'/self.image/tag
        folder.mkdir(parents=True,exist_ok=True)
        if (folder/'summary.json').exists():return json.loads((folder/'summary.json').read_text())
        seed=f'raon-sweep-v1/{tag}/{rep}'
        lengths=lengths or [length]*users
        assert len(lengths)==users and all(256<=n<=100000 for n in lengths)
        plan=[];bodies=[]
        for i in range(users):
            txt=make_text((matched_prompt or seed)+f'/{i}',lengths[i],self.cal['overhead'],shared)
            if matched_prompt and i==users-1:
                # Keep the other clients identical. A different first reading in
                # the perturbed prompt prevents a prefix hit on the paired replay.
                token_index=0 if '-4-' in tag else 1
                first,rest=txt.split(' ',1)
                txt=WORDS[(WORDS.index(first)+1+token_index)%len(WORDS)]+' '+rest
            rid='rp'+(('feed'+digest(seed+str(i))[:28]) if trace and i==trace_index else digest(seed+str(i))[:32])
            plan.append(dict(index=i,id=rid,sha256=digest(txt),target=lengths[i],max_tokens=limit))
            payload=dict(model='Raon-1-mini',messages=template(txt),temperature=0,stream=True,stream_options={'include_usage':True},chat_template_kwargs={'enable_thinking':False},max_tokens=limit,ignore_eos=True)
            if tag.startswith(('quality-','cache-tail-')):payload.update(logprobs=True,top_logprobs=3)
            bodies.append(json.dumps(payload,separators=(',',':')).encode())
        dump(folder/'plan.json',plan)
        marker=ROOT/'data'/self.image/'db'/('diagnostic-'+plan[trace_index]['id'])
        if trace:marker.touch()
        frames=[];done=asyncio.Event();gate=asyncio.Event();rows=[]
        async def monitor():
            with gzip.open(folder/'metrics.jsonl.gz','wt',compresslevel=1) as f:
                while True:
                    now=time.time()
                    try:
                        body=await self.observation()
                        f.write(json.dumps([now,200,body])+'\n');frames.append(metrics(body))
                    except Exception as e:f.write(json.dumps([now,0,type(e).__name__])+'\n')
                    if done.is_set():break
                    try:await asyncio.wait_for(done.wait(),max(.05,1-(time.time()-now)))
                    except asyncio.TimeoutError:pass
        async def one(i):
            await gate.wait();sent=time.time();r=dict(index=i,id=plan[i]['id'],sent=sent,first=None,status='incomplete',usage={});parts=[]
            try:
                async with self.s.post(URL+'/v1/chat/completions',data=bodies[i],headers={'Content-Type':'application/json','X-Request-Id':r['id']},timeout=aiohttp.ClientTimeout(total=timeout)) as resp:
                    r['http']=resp.status
                    if resp.status!=200:
                        r['status']='http_error';r['detail']=(await resp.text())[:300]
                    else:
                        async for line in resp.content:
                            if not line.startswith(b'data:'):continue
                            x=line[5:].strip()
                            if x==b'[DONE]':r['status']='ok' if r['first'] else 'empty';break
                            x=json.loads(x)
                            if x.get('usage'):r['usage']=x['usage']
                            for ch in x.get('choices',[]):
                                logp=ch.get('logprobs') or {}
                                if logp.get('content'):r.setdefault('logprobs',[]).extend(logp['content'])
                                token=ch.get('delta',{}).get('content') or ''
                                parts.append(token)
                                if token.strip() and r['first'] is None:r['first']=time.time()
            except asyncio.TimeoutError:r['status']='timeout'
            except Exception as e:r['status']=type(e).__name__
            finally:r['end']=time.time();r['text']=''.join(parts);rows.append(r)
        tasks=[asyncio.create_task(one(i)) for i in range(users)]
        watcher=asyncio.create_task(monitor())
        watch_start=time.monotonic()
        while not frames and not watcher.done():
            if time.monotonic()-watch_start>45:
                watcher.cancel()
                for t in tasks:t.cancel()
                raise RuntimeError('metrics endpoint unavailable before dispatch')
            await asyncio.sleep(.02)
        start=time.time();gate.set()
        try:await asyncio.gather(*tasks)
        finally:
            if trace:marker.unlink(missing_ok=True)
        end=time.time();dump(folder/'requests.json',sorted(rows,key=lambda r:r['index']))
        # A cancelled HTTP request may still be in tokenization or in the scheduler.
        consecutive=0
        deadline=time.monotonic()+240
        while consecutive<3:
            m=metrics(await self.observation())
            consecutive=consecutive+1 if m.get('vllm:num_requests_running',-1)==0 and m.get('vllm:num_requests_waiting',-1)==0 else 0
            if time.monotonic()>deadline:raise RuntimeError(f'queue failed to drain after {tag}')
            await asyncio.sleep(.4)
        done.set();await watcher
        ok=[r for r in rows if r['status']=='ok'];tt=[r['first']-start for r in ok];visible=[r for r in rows if r['first']];dur=end-start
        def delta(k):return frames[-1].get('vllm:'+k,0)-frames[0].get('vllm:'+k,0)
        def peak(k):return max((v.get('vllm:'+k,0) for v in frames),default=0)
        actual=sorted({r['usage'].get('prompt_tokens') for r in ok})
        for r in ok:
            expected=lengths[r['index']]
            if r['usage'].get('prompt_tokens')!=expected:raise RuntimeError(f'{tag}: expected {expected}, served {r["usage"]}')
        s=dict(tag=tag,image=self.image,context=length,users=users,mode=mode,output_limit=limit,deadline_s=timeout,start=start,end=end,completed=len(ok),first_seen=len(visible),within_1s=sum(r['first']-start<=1 for r in visible),errors=sum(r['status'] not in ('ok','timeout') for r in rows),timeouts=sum(r['status']=='timeout' for r in rows),p50=quant(tt,50),p95=quant(tt,95),p95_e2e=quant([r['end']-start for r in ok],95),dispatch_spread_ms=1000*(max(r['sent'] for r in rows)-start),prompt_tokens=actual,output_tokens=sum(r['usage'].get('completion_tokens',0) for r in ok),server_prompt=delta('prompt_tokens_total'),server_generated=delta('generation_tokens_total'),prefix_hits=delta('prefix_cache_hits_total'),prefix_queries=delta('prefix_cache_queries_total'),peak_wait=peak('num_requests_waiting'),peak_running=peak('num_requests_running'),peak_kv=peak('kv_cache_usage_perc'),preemptions=delta('num_preemptions_total'))
        s['pass']=len(ok)==users and s['p95']<=1
        dump(folder/'summary.json',s)
        print(tag,length,users,len(ok),s['timeouts'],'p95',round(s['p95'] or 0,3),'kv',round(s['peak_kv'],3),'wait',s['peak_wait'],flush=True)
        return s
async def main(a):
    global WORDS
    cal=json.loads((ROOT/'tokenizer-calibration.json').read_text());WORDS=cal['words']
    env=Path('/home/admin2/raon-vllm/server.env').read_text().splitlines()
    key=next(l.split('=',1)[1].strip().strip('"').strip("'") for l in env if l.startswith('VLLM_API_KEY='))
    async with aiohttp.ClientSession(headers={'Authorization':'Bearer '+key},connector=aiohttp.TCPConnector(limit=280),read_bufsize=131072) as s:
        c=Client(s,a.image,cal);stage=c.stage
        if a.action=='sweep':
            for l in [256,4096,100000]:await stage(f'warm-{l}',l,1,limit=8,timeout=360)
            for l in LENGTHS:
                for u in USERS:
                    await stage(f'grid-{l}-{u}',l,u,timeout=120 if u==1 else 60)
            for l in [8192,100000]:
                common='shared'+str(l)
                await stage(f'prime-{l}',l,1,shared=common,mode='prime',timeout=240)
                await stage(f'shared-{l}-16',l,16,shared=common,mode='shared',timeout=120)
        else:await stage(a.tag,a.length,a.users,limit=a.output,timeout=a.timeout,trace=a.trace)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['calibrate','sweep','one']);p.add_argument('image',nargs='?');p.add_argument('--tag');p.add_argument('--length',type=int);p.add_argument('--users',type=int,default=1);p.add_argument('--output',type=int,default=8);p.add_argument('--timeout',type=int,default=180);p.add_argument('--trace',action='store_true');a=p.parse_args()
    if a.action=='calibrate':calibrate()
    else:asyncio.run(main(a))
