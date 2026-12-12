"""Join the last user's prefill/decode transition with shared CUDA events on the same step."""
from pathlib import Path
import json, sqlite3, sys
r=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text())
out={}
for arm in sys.argv[1:]:
    dbfile=r/'traces'/arm/'profiling.sqlite'
    if not dbfile.exists():dbfile=r/'data'/arm/'db/profiling.sqlite'
    db=sqlite3.connect(f'file:{dbfile}?mode=ro',uri=True)
    cases={}
    for tag in [f'edge-8-2432-{o:+d}-{k}' for o in (-4,4) for k in range(5)]+[f'cliff-trace-{o:+d}-paired' for o in (-4,4)]:
        path=r/'results'/arm/tag
        s=read(path/'summary.json');req=read(path/'requests.json')[-1]
        who=req['id'];steps=[]
        for st,ts,mp in db.execute("select step,ts,payload from event where kind='member' and req=? order by id",(who,)):
            member=json.loads(mp)
            b=json.loads(db.execute("select payload from event where kind='batch' and step=?",(st,)).fetchone()[0])
            g=db.execute("select payload from event where kind='gpu' and step=?",(st,)).fetchone()
            steps.append(dict(step=st,ms_from_burst=ts-s['start']*1000,tokens=member['tokens'],prefill=member['prefill'],context=member['context'],entire_batch_tokens=b['tokens'],running=b['running'],waiting=b['waiting'],gpu_ms=json.loads(g[0])['ms'] if g else None))
        assert steps,tag
        cases[tag]=dict(first_s=req['first']-s['start'],steps=steps)
    out[arm]=cases;db.close()
(r/'cliff-steps.json').write_text(json.dumps(out,indent=2))
for a,cs in out.items():
    for tag in ('edge-8-2432--4-2','edge-8-2432-+4-2','cliff-trace--4-paired','cliff-trace-+4-paired'):
        print(a,tag,[(s['prefill'],s['entire_batch_tokens'],round(s['gpu_ms'] or 0,1)) for s in cs[tag]['steps'] if s['prefill']])
