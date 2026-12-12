import sqlite3,sys
from pathlib import Path
private=Path(__file__).resolve().parents[1]/'private'
label=sys.argv[1]
source=private/'data'/label/'db/profiling.sqlite'
dest=private/'snapshots'/(label+'.sqlite')
assert source.is_file() and not dest.exists()
with sqlite3.connect(source.as_uri()+'?mode=ro',uri=True) as a, sqlite3.connect(dest) as b:
    a.backup(b)
    assert b.execute('pragma integrity_check').fetchone()==('ok',)
