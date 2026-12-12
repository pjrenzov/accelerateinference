"""Validate delivered replay evidence, raw capture blobs and restoration state."""
import collections,gzip,hashlib,json,sqlite3,zlib
from pathlib import Path
R=Path(__file__).resolve().parent.parent
def load(p):return json.loads(p.read_text())
out={'stages':0,'arrivals_by_image':collections.Counter(),'metrics_status':collections.Counter(),'captures':{}}
for f in sorted((R/'results').glob('*/*/summary.json')):
    root=f.parent; s=load(f); plan=load(root/'plan.json');rs=[json.loads(x) for x in (root/'requests.jsonl').read_text().splitlines()]
    assert len({x['id'] for x in rs})==len(rs)==len(plan)==s['n']
    assert {v['id'] for v in rs}=={v['id'] for v in plan}
    assert sum(r['status']=='ok' for r in rs)==s['ok']
    for r in rs:
        if r['status']=='ok':
            assert r['scheduled']-.1<=r['sent']<=r['first']<=r['end']
            assert r['usage']['completion_tokens']==r['limit']
    with gzip.open(root/'metrics.jsonl.gz','rt') as m:
        for entry in map(json.loads,m):out['metrics_status'][entry[1]]+=1
    out['stages']+=1;out['arrivals_by_image'][s['image']]+=len(rs)
    if s['image']=='mitigation':
        src=R/'results/profile'/s['stage']/'plan.json'
        if src.exists():assert src.read_bytes()==(root/'plan.json').read_bytes()
for f in (R/'traces').glob('*/profiling.sqlite'):
    db=sqlite3.connect('file:'+str(f)+'?mode=ro&immutable=1',uri=True)
    assert db.execute('pragma quick_check').fetchone()[0]=='ok'
    out['captures'][f.parent.name]=[sum(x['kind']=='kernel' for x in json.loads(zlib.decompress(blob))) for blob, in db.execute('select compressed from capture_raw order by event_id')]
assert sum(out['captures']['profile'])>0 and sum(out['captures']['smoke-prof'])>0
restore=load(R/'restoration.json')
assert restore['visible'] and restore['completed'] and restore['experiment_containers']==''
out['restored_model']=restore['models']
(R/'validation.json').write_text(json.dumps(out,indent=2))
