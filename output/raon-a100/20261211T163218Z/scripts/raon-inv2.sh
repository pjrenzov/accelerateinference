set -eu
cd ~/raon-vllm
date -u
readlink -f runtime/bin/python
du -sh runtime fork ~/.local/share/uv/python ~/.cache/flashinfer 2>/dev/null || :
ls -ld fork/.git runtime/lib/python*/site-packages/vllm
ls -l runtime/bin/python* 
cat runtime/pyvenv.cfg
for k in fork runtime/lib/python*/site-packages/vllm Raon-1-mini Raon-1-mini-nvfp4; do git -C "$k" rev-parse HEAD 2>/dev/null || :; done
ls -A fork | head -20
runtime/bin/python - <<'PY'
import os,json,glob
for f in ['manifest.json','nvfp4-manifest.json','fork-tree.json']:
 d=json.load(open(f)); print(f,list(d)[:10] if isinstance(d,dict) else type(d),{k:d[k] for k in ['sha','revision','commit','modelId','id'] if isinstance(d,dict) and k in d})
print('env names', [l.split('=',1)[0] for l in open('server.env') if '=' in l])
for p in glob.glob('runtime/lib/python*/site-packages/vllm*')[:8]: print(os.path.realpath(p))
PY
find runtime -name '*.pre-profile' | head -30
apt-cache policy docker.io containerd runc
ls -ld /var/lib/docker /etc/docker /usr/local/cuda* 2>/dev/null || :
du -sh ~/.cache/* | sort -hr | head -15
readlink -f /usr/bin/python3
ls -la /etc/cdi /var/run/cdi 2>/dev/null || :
