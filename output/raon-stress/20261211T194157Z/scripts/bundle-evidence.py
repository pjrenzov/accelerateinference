"""Export only the finished, de-identified experiment evidence for this local report."""
from pathlib import Path
import tarfile
r=Path(__file__).resolve().parents[1]
manifest=r/'evidence-sha256.txt'
assert (r/'restoration.json').is_file() and manifest.exists()
files={r/row.split('  ',1)[1] for row in manifest.read_text().splitlines()}
files.add(manifest);files.update((r/'scripts').glob('*.py'));files.update((r/'scripts').glob('*.sh'))
for glob in ['*-families.json','*-kernels.json','*-timeline.json','*-capacity.json','*-recovery.json','standard-provenance.json','tokenizer-calibration.json','matched-confirm.json','reading-accuracy.json','export-logs/build-*.identifiers','export-logs/images.txt','export-logs/*-screen.txt','export-logs/dense-evaluation.txt','export-logs/bare-verification.txt','export-logs/edge-reference.txt','export-logs/opt-recovery.txt']:
    files.update(r.glob(glob))
assert all(p.is_file() and p.resolve().is_relative_to(r) for p in files)
out=r/'final-evidence.tgz'
tmp=out.with_suffix('.tmp')
with tarfile.open(tmp,'w:gz',compresslevel=3) as t:
    for p in sorted(files):t.add(p,arcname=str(p.relative_to(r)),recursive=False)
tmp.replace(out)
print(len(files),'files;',out.stat().st_size,'compressed bytes')
