"""Compare paired serving trials and attach the final request to the shared GPU step."""
import json
import math
import random
import re
import sqlite3
import statistics
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
previous = root.parents[1] / "raon-stress/20261211T194157Z/results/plaincheck"
words = json.loads((root / "tokenizer-calibration.json").read_text())["words"]
def read(path):
    return json.loads(path.read_text())

def quant(xs, percent=95):
    xs = sorted(xs)
    if not xs:
        return None
    pos = (len(xs) - 1) * percent / 100
    lo = math.floor(pos)
    return xs[lo] + (xs[math.ceil(pos)] - xs[lo]) * (pos - lo)

def joined_steps(db, rid):
    rows = db.execute("""
        SELECT m.step, m.payload, g.payload, b.payload
        FROM event m JOIN event b ON b.step=m.step AND b.kind='batch'
        LEFT JOIN event g ON g.step=m.step AND g.kind='gpu'
        WHERE m.kind='member' AND m.req=? ORDER BY m.id
    """, (rid,))
    return [dict(step=step, member=json.loads(member), batch=json.loads(batch),
                 elapsed_ms=json.loads(gpu)['ms'] if gpu else None)
            for step, member, gpu, batch in rows]

def summarize(stages):
    return dict(n=len(stages), finished=sum(t['completed'] for t in stages),
                req_total=sum(t['users'] for t in stages), p95=quant([x for t in stages for x in t['ttft']]),
                e2e_p95=quant([x for t in stages for x in t['e2e']]),
                p95_each=[t['p95'] for t in stages], passed=sum(t['passed'] for t in stages),
                prefix_hits=sum(t['hits'] for t in stages),
                preemptions=sum(t['preemptions'] for t in stages))

def summarize_arm(arm):
    folder=root/'results'/arm
    traced=root/'traces'/arm/'profiling.sqlite'
    db=sqlite3.connect(f'file:{traced}?mode=ro',uri=True) if traced.exists() else None
    groups={}
    tails={}
    quality=[]
    logits=[]
    for trial in sorted(folder.iterdir()):
        tag=trial.name
        if not (trial/'summary.json').exists():
            continue
        s=read(trial/'summary.json')
        plan=read(trial/'plan.json')
        reference=root/'results/reference'/tag/'plan.json'
        if reference.exists():
            assert plan==read(reference),(arm,tag)
        old=previous/tag/'plan.json'
        if old.exists() and tag.startswith(('edge-8','confirm-')):
            assert plan==read(old),(arm,tag,'prior')
        requests=sorted(read(trial/'requests.json'),key=lambda q:q['index'])
        if tag.startswith(('edge-8','confirm-')):
            group='ten' if tag.startswith('confirm-') else 'above' if '+4-' in tag else 'below'
            stages=groups.setdefault(group,[])
            passed=s['completed']==s['users'] and s['p95']<=1.
            stages.append(dict(tag=tag,users=s['users'],completed=s['completed'],p95=s['p95'],
                               passed=passed,hits=s['prefix_hits'],preemptions=s['preemptions'],
                               ttft=[q['first']-s['start'] for q in requests if q['first']],
                               e2e=[q['end']-s['start'] for q in requests if q['status']=='ok']))
            if group=='above' and db:
                steps=joined_steps(db,requests[-1]['id'])
                tails[tag]=[x for x in steps if x['member']['prefill'] and x['member']['context']-x['member']['prefill']>=2432]
        if tag.startswith('quality-'):
            baseline={q['index']:q for q in read(root/'results/reference'/tag/'requests.json')}
            for q in requests:
                seed='tail-prefix-'+tag.rsplit('-',1)[1] if 'cache' in tag else f"raon-sweep-v1/{tag}/0/{q['index']}"
                expected=random.Random(seed).choices(words,k=8)
                numbers=re.findall(r'(?<!\d)\d{3}(?!\d)',q['text'])[:8]
                orig=baseline[q['index']]
                diffs=[]
                for a,b in zip(orig.get('logprobs',[]),q.get('logprobs',[])):
                    if a['token']!=b['token']:
                        break
                    diffs.append(abs(a['logprob']-b['logprob']))
                logits.extend(diffs)
                quality.append(dict(tag=tag,idx=q['index'],complete=q['status']=='ok',
                                    exact=numbers==expected,positions=sum(a==b for a,b in zip(numbers,expected)),
                                    exact_text=q['text']==orig['text'],
                                    exact_to_stop=q['text'].partition('<|im_end|>')[0]==orig['text'].partition('<|im_end|>')[0],prefix_hits=s['prefix_hits']))
    if db: db.close()
    ms=[sum(x['elapsed_ms'] for x in entries if x['elapsed_ms'] is not None) for entries in tails.values() if entries and all(x['elapsed_ms'] is not None for x in entries)]
    return dict(groups={k:summarize(v) for k,v in groups.items()},
                tail_ms_each=ms,tail_median_ms=statistics.median(ms) if ms else None,tail_steps=tails,
                quality={kind:dict(n=len(qs),complete=sum(q['complete'] for q in qs),
                           exact=sum(q['exact'] for q in qs),numbers=sum(q['positions'] for q in qs),
                           exact_output_vs_reference=sum(q['exact_text'] for q in qs),
                           exact_visible_to_first_stop=sum(q['exact_to_stop'] for q in qs),
                           hits=[q['prefix_hits'] for q in qs] if kind=='cache' else None)
                         for kind,qs in [('edge',[q for q in quality if 'edge' in q['tag']]),
                                         ('cache',[q for q in quality if 'cache' in q['tag']])]},
                matched_logprob_tokens=len(logits),logprob_absolute_delta_p95=quant(logits))
out={arm:summarize_arm(arm) for arm in sys.argv[1:]}
(root/'comparison.json').write_text(json.dumps(out,indent=2))
for arm,x in out.items():
    print(arm,{k:(round(v['p95'],3),v['passed'],v['n']) for k,v in x['groups'].items()},'tail',x['tail_median_ms'],'quality',x['quality'])
