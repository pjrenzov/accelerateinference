"""Check cache replay identity and the between-bucket concurrency controls."""
from pathlib import Path
import json,random,re,statistics,sys
root=Path(__file__).resolve().parents[1]
cal=json.loads((root/'tokenizer-calibration.json').read_text())
def read(p):return json.loads(p.read_text())
out={}
for arm in sys.argv[1:]:
    base=root/'results'/arm
    cached=[]
    for rep in range(3):
        cold=base/f'cache-tail-cold-{rep}'
        hit=base/f'cache-tail-hit-{rep}'
        if not (hit/'summary.json').exists():continue
        cp,hp=[read(p/'plan.json')[0] for p in (cold,hit)]
        assert cp['sha256']==hp['sha256']
        a,b=[read(p/'requests.json')[0] for p in (cold,hit)]
        sums=[read(p/'summary.json') for p in (cold,hit)]
        expected=random.Random(f'cache-tail-pair/{rep}/0').choices(cal['words'],k=8)
        expected[0]=cal['words'][(cal['words'].index(expected[0])+2)%len(cal['words'])]
        extract=lambda x:re.findall(r'(?<!\d)\d{3}(?!\d)',x['text'])[:8]
        cached.append(dict(rep=rep,complete=(a['status']==b['status']=='ok'),cold_prompt_tokens=a['usage']['prompt_tokens'],
                    cache_prompt_tokens=b['usage']['prompt_tokens'],cold_hits=sums[0]['prefix_hits'],warm_hits=sums[1]['prefix_hits'],
                    cold_ms=1000*sums[0]['p95'],hit_ms=1000*sums[1]['p95'],exact_text=a['text']==b['text'],
                    same_before_stop=a['text'].partition('<|im_end|>')[0]==b['text'].partition('<|im_end|>')[0],
                    recall_correct_cold=extract(a)==expected,recall_correct_hit=extract(b)==expected))
    widths={}
    for w in (41,97,193):
        trials=list(sorted(base.glob(f'width-{w}-*')))
        ss=[read(p/'summary.json') for p in trials if (p/'summary.json').exists()]
        if not ss:continue
        for p in trials:
            if (root/'results/stockplain'/p.name/'plan.json').exists():
                assert read(p/'plan.json')==read(root/'results/stockplain'/p.name/'plan.json')
        widths[w]=dict(requests=sum(x['users'] for x in ss),complete=sum(x['completed'] for x in ss),
                       preemptions=sum(x['preemptions'] for x in ss),
                       peak_kv_fraction=max(x['peak_kv'] for x in ss),peak_waiting=max(x['peak_wait'] for x in ss),
                       median_burst_p95_s=statistics.median(x['p95'] for x in ss),
                       median_e2e_p95_s=statistics.median(x['p95_e2e'] for x in ss),
                       median_output_tps=statistics.median(x['output_tokens']/(x['end']-x['start']) for x in ss))
    out[arm]=dict(checkpoint=cached,widths=widths)
(root/'guard-results.json').write_text(json.dumps(out,indent=2))
for arm in out:
    print(arm,[(x['cold_hits'],x['warm_hits'],x['recall_correct_cold'],x['recall_correct_hit']) for x in out[arm]['checkpoint']], out[arm]['widths'])
