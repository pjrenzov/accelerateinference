"""Inspect archived image files without starting any serving arm."""
import hashlib
import io
import json
import re
import subprocess
import tarfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
archive = Path.home()/'raon-experiments'
docker = ['sudo','-n',str(archive/'20261211T163218Z/bin/docker'),'-H','unix:///run/raon-exp.sock']
images = dict(line.split() for line in (archive/'20261211T221703Z/image-ids.txt').read_text().splitlines())
for path in (archive/'20261211T194157Z/export-logs').glob('build-*.identifiers'):
    for digest,tag in re.findall(r'^(sha256:\w+) \[([^\]]+)\]',path.read_text(),re.M):
        images[tag]=digest
modules=['raon_deep.py','raon_profile.py','raon_macro.py']
result={}
for tag,digest in sorted(images.items()):
    found=subprocess.check_output(docker+['image','inspect','-f','{{.Id}}',tag],text=True).strip()
    assert found==digest
    container=subprocess.check_output(docker+['create','--network=none',digest,'/bin/true'],text=True).strip()
    try:
        files={}
        for name in modules:
            item=f'{container}:/home/admin2/raon-vllm/runtime/lib/python3.12/site-packages/{name}'
            read=subprocess.run(docker+['cp',item,'-'],capture_output=True)
            if read.returncode:
                assert b'Could not find' in read.stderr or b'no such file' in read.stderr
                files[name]=None
            else:
                with tarfile.open(fileobj=io.BytesIO(read.stdout)) as tar:
                    content=tar.extractfile(tar.getmembers()[0]).read()
                files[name]=hashlib.sha256(content).hexdigest()
        result[tag]=dict(image=digest,installed_module_sha256=files)
    finally:
        subprocess.run(docker+['rm',container],check=True,stdout=subprocess.DEVNULL)
(root/'image-versions.json').write_text(json.dumps(result,indent=2)+'\n')
