"""Compare the exact greedy strings of the plain finalist and its plain control."""
import json,sys,statistics,re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text())
stock,candidate=sys.argv[1:3]
out={}
for prefix in ('quality-edge-','quality-cache-','cache-tail-hit-'):
    pairs=[]
    for p in sorted((root/'results'/stock).glob(prefix+'*/requests.json')):
        other=root/'results'/candidate/p.parent.name
        assert read(p.parent/'plan.json')==read(other/'plan.json')
        for a,b in zip(read(p),read(other/'requests.json'),strict=True):
            assert a['id']==b['id']
            atext,btext=a['text'],b['text']
            anum,bnum=[re.findall(r'(?<!\d)\d{3}(?!\d)',t)[:8] for t in (atext,btext)]
            lp=[]
            for x,y in zip(a.get('logprobs',[]),b.get('logprobs',[])):
                if x['token']!=y['token']:break
                lp.append(abs(x['logprob']-y['logprob']))
            pairs.append((atext==btext,atext.partition('<|im_end|>')[0]==btext.partition('<|im_end|>')[0],anum==bnum,lp))
    vals=sorted(d for a,b,c,lp in pairs for d in lp)
    out[prefix]=dict(requests=len(pairs),exact_32_token_string=sum(t[0] for t in pairs),
                   exact_text_through_first_stop=sum(t[1] for t in pairs),
                   same_first_eight_readings=sum(t[2] for t in pairs),
                   comparable_logprobs=len(vals),mean_abs_logprob_delta=statistics.mean(vals),
                   p95_abs_logprob_delta=statistics.quantiles(vals,n=20,method='inclusive')[18])
(root/'plain-quality.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out))
