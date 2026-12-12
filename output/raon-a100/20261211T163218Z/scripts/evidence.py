"""Summarize scheduler evidence during the earliest repeatable profiler failure."""
import collections,json,sqlite3,statistics
from pathlib import Path
R=Path(__file__).resolve().parent.parent
b=json.loads((R/'results/profile/boundary.json').read_text()); rate=b['fail']; assert rate
db=sqlite3.connect('file:'+str(R/'data/profile/db/profiling.sqlite')+'?mode=ro',uri=True)
for f in (R/'results/profile').glob('short-*/summary.json'):
    s=json.loads(f.read_text())
    if s['rate']!=rate: continue
    bounds=(s['start']*1000,s['end']*1000)
    data=collections.defaultdict(list)
    for kind,p in db.execute('select kind,payload from event where ts between ? and ? and kind in ("batch","wait","preempt","gpu")',bounds):
        data[kind].append(json.loads(p))
    busy=[x for x in data['batch'] if x['waiting']>0]
    print(s['stage'],s['tt95'],dict(collections.Counter(x['reason'] for x in data['wait'])),len(data['preempt']),len(busy),dict(collections.Counter(x['width'] for x in busy)),max((x['kv'] for x in data['batch']),default=None),statistics.median(x['ms'] for x in data['gpu']) if data['gpu'] else None)
