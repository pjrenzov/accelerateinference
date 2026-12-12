"""Verify cached artifacts and install a replay-only cap in a mounted adapter copy."""
import hashlib
import json
import pathlib
import sys

root = pathlib.Path(__file__).resolve().parents[1]
private = root / 'private'
v = pathlib.Path.home() / 'raon-vllm'
def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(4 << 20), b''):
            h.update(block)
    return h.hexdigest()

provenance = json.loads((pathlib.Path.home()/'raon-experiments/20261211T194157Z/standard-provenance.json').read_text())
files = {}
for line in provenance['previous_model_provenance'].splitlines():
    if '  Raon-1-mini' in line:
        digest, name = line.split()
        assert sha(v/name) == digest
        files[name] = digest
for name, expected in [('manifest','0e4f53b9a81dd0fac2da1cf0967a8a960b9f7e25'),('nvfp4-manifest','8ccc6b00cca31b79384eef106cc6e53b5d693b11'),('fork-tree','7dcdc8a35f1d76a03fa74af6c022ff6be0ef3bf0')]:
    obj = json.loads((v/(name+'.json')).read_text())
    assert obj['sha'] == expected
    if name == 'nvfp4-manifest':
        for item in obj['siblings']:
            if item['rfilename'].endswith('.safetensors'):
                p = v/'Raon-1-mini-nvfp4'/item['rfilename']
                assert p.stat().st_size == item['size']
                files[p.name] = sha(p)
                assert files[p.name] == item['lfs']['sha256']
adapter = private/'raon_deep.py'
s = adapter.read_text()
before = '    if not diagnostic and (not EVERY'
assert s.count(before) == 1 and 'capture_start=capture_start' in s
# Every diagnostic service has its own worker and database. Only one marker is allowed.
guard = '''    if diagnostic:
        if captures >= 2:
            yield
            return
        captures += 1
'''
mounted = private/'bounded.py'
mounted.write_text(s.replace(before,guard+before))
(root/'verified-assets.json').write_text(json.dumps(dict(files=files,baked={p.name:sha(p) for p in private.glob('raon_*.py')},mounted_sha256=sha(mounted)),indent=2))
