"""Copy finished experiment traces only and remove the existing key from service logs."""
import sqlite3,shutil
from pathlib import Path
r=Path(__file__).resolve().parents[1]
key=next(l.split('=',1)[1].strip().strip('"').strip("'") for l in Path('/home/admin2/raon-vllm/server.env').read_text().splitlines() if l.startswith('VLLM_API_KEY=')).encode()
assert len(key)>5
for f in (r/'data').glob('*/db/profiling.sqlite'):
    final=r/'traces'/f.parents[1].name/f.name
    if not (r/'logs'/(f.parents[1].name+'.state')).exists():continue
    final.parent.mkdir(exist_ok=True,parents=True)
    source=[f,f.with_name(f.name+'-wal')]
    if final.exists() and final.stat().st_mtime>max(x.stat().st_mtime for x in source if x.exists()):continue
    with sqlite3.connect(f'file:{f}?mode=ro',uri=True) as db,sqlite3.connect(final) as dest:db.backup(dest)
for f in (r/'logs').glob('*'):
    if f.is_file():
        p=r/'export-logs'/f.name;p.parent.mkdir(exist_ok=True)
        p.write_bytes(f.read_bytes().replace(key,b'[redacted]'))
