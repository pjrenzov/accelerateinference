"""Export checkpoint-consistent experiment DB snapshots and credential-free logs."""
from pathlib import Path
import sqlite3, json, re, shutil, hashlib
R=Path(__file__).resolve().parent.parent
key=next(l.split('=',1)[1].strip().strip('"').strip("'") for l in (Path.home()/'raon-vllm/server.env').read_text().splitlines() if l.startswith('VLLM_API_KEY='))
assert len(key)>4
out=R/'export'
out.mkdir(exist_ok=True)
for name in ('scripts','results','profiling'):
    if (R/name).exists(): shutil.copytree(R/name,out/name,dirs_exist_ok=True,ignore=shutil.ignore_patterns('._*','__pycache__'))
shutil.copy2(R/'schedule.jsonl',out/'schedule.jsonl')
for db in (R/'data').glob('*/db/profiling.sqlite'):
    target=out/'traces'/db.parents[1].name/db.name; target.parent.mkdir(exist_ok=True,parents=True)
    wal=db.with_name(db.name+'-wal')
    if target.exists() and target.stat().st_mtime>max(p.stat().st_mtime for p in (db,wal) if p.exists()): continue
    with sqlite3.connect(f'file:{db}?mode=ro',uri=True) as a,sqlite3.connect(target) as b: a.backup(b)
(out/'logs').mkdir(exist_ok=True)
for f in (R/'logs').glob('*'):
    if f.is_file():
        data=f.read_bytes().replace(key.encode(),b'[redacted]')
        (out/'logs'/f.name).write_bytes(data)
for f in out.rglob('*'):
    if f.is_file() and f.suffix in {'.txt','.log','.json','.jsonl','.py','.sh','.state'}:
        assert key.encode() not in f.read_bytes(),f
