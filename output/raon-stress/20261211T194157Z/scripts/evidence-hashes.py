from pathlib import Path
import hashlib, sys
root=Path(__file__).resolve().parents[1]
manifest=root/'evidence-sha256.txt'
def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest() if hasattr(hashlib,'file_digest') else hashlib.sha256(f.read()).hexdigest()
if sys.argv[1]=='create':
    files=[]
    for arm in ('standard','randomprof','plaincheck','optcheck','optbare','edgebase','optrecover'):
        for f in (root/'results'/arm).glob('*/*'):
            if f.is_file() and f.name in ('plan.json','requests.json','metrics.jsonl.gz','summary.json'):
                files.append(f)
        files.extend([root/'export-logs'/(arm+'.log'),root/'export-logs'/(arm+'.state')])
    files.extend(root/'traces'/a/'profiling.sqlite' for a in ('randomprof','optcheck','edgebase','optrecover'))
    files.extend(root/f for f in ('model-revisions.json','gpu-samples.csv','random-manifest.json','random-incident.json','restoration.json','cleanup.txt','build/dense-prefill/patch.py','build/dense-prefill/Dockerfile'))
    assert all(f.is_file() for f in files)
    manifest.write_text(''.join(sha(f)+'  '+str(f.relative_to(root))+'\n' for f in sorted(files)))
else:
    mismatch=[]
    for row in manifest.read_text().splitlines():
        expected,path=row.split('  ',1);p=root/path
        if not p.is_file() or sha(p)!=expected: mismatch.append(path)
    assert not mismatch,mismatch[:15]
print(len(manifest.read_text().splitlines()),'evidence files',sys.argv[1])
