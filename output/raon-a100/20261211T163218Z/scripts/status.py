import collections,json,pathlib,time,sqlite3
r=pathlib.Path(__file__).resolve().parent.parent
for f in sorted((r/'results').glob('*/*/summary.json'),key=lambda f:f.stat().st_mtime)[-6:]:
 s=json.loads(f.read_text()); print(s['image'],s['stage'],s['ok'],s['n'],'p95',round(s['tt95'] or 0,3),'rps',round(s['completed_rps'],3),'client late/missed',s['delayed50'],s['missed'])
for f in (r/'results').glob('*/*/plan.json'):
 if (f.parent/'summary.json').exists():continue
 rec=f.parent/'requests.jsonl';rows=[json.loads(x) for x in rec.read_text().splitlines()] if rec.exists() else []
 print('active',f.parent.relative_to(r),len(rows),'/',len(json.loads(f.read_text())),collections.Counter(x['status'] for x in rows))
for f in (r/'results').glob('*/boundary.json'):print(f.parent.name,f.read_text())
f=r/'data/smoke-prof/db/profiling.sqlite'
if f.exists():
 try:
  with sqlite3.connect(f'file:{f}?mode=ro',uri=True) as db:print('smoke kernels',db.execute("select json_extract(value,'$[0]'),sum(json_extract(value,'$[3]')) from event,json_each(event.payload,'$.groups') where kind='capture' group by 1").fetchall())
 except sqlite3.Error as e:print(e)
