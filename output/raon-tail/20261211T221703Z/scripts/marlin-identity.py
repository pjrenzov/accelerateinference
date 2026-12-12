"""Hash Marlin dispatch and the native library containing the registered Marlin op."""
import hashlib, json, sysconfig
from pathlib import Path
root=Path(sysconfig.get_paths()['purelib'])/'vllm'
candidates=[root/'model_executor/kernels/linear/nvfp4/marlin.py',
            root/'model_executor/layers/quantization/utils/marlin_utils_fp4.py']
candidates+=sorted(p for p in root.glob('*.so') if p.name.startswith(('_C.','_C_','_moe_C')))
assert all(p.exists() for p in candidates) and any(p.suffix=='.so' for p in candidates)
out={}
for p in candidates:
    with p.open('rb') as f: out[str(p.relative_to(root))]=hashlib.file_digest(f,'sha256').hexdigest()
print(json.dumps(out,sort_keys=True))
