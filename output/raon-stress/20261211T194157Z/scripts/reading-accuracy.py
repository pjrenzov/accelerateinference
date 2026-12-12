"""Score the exact eight numbers requested by each held-out synthetic chat."""
import json, re, random, sys
from pathlib import Path
r=Path(__file__).resolve().parents[1]
words=json.loads((r/'tokenizer-calibration.json').read_text())['words']
out={}
for arm in sys.argv[1:]:
    scores=[]
    for f in sorted((r/'results'/arm).glob('quality-*/requests.json')):
        tag=f.parent.name
        for row in json.loads(f.read_text()):
            assert row['status']=='ok'
            numbers=re.findall(r'(?<!\d)\d{3}(?!\d)',row['text'])[:8]
            expected=random.Random(f"raon-sweep-v1/{tag}/0/{row['index']}").choices(words,k=8)
            scores.append(dict(tag=tag,index=row['index'],all_eight=numbers==expected,correct=sum(x==y for x,y in zip(numbers,expected)),expected=expected,observed=numbers))
    assert scores,arm
    out[arm]=dict(requests=len(scores),prompts_exact=sum(s['all_eight'] for s in scores),correct_numbers=sum(s['correct'] for s in scores),positions=8*len(scores),rows=scores)
(r/'reading-accuracy.json').write_text(json.dumps(out,indent=2))
print({k:{i:j for i,j in v.items() if i!='rows'} for k,v in out.items()})
