import os, pwd, shutil, subprocess as sp, pathlib as p
def run(args):
 r=sp.run(args,capture_output=True,text=True)
 return r.stdout.strip()
for k in ['docker','podman','nerdctl','ctr','nvidia-ctk','nvidia-container-runtime','skopeo','debootstrap']:
 print(k,shutil.which(k))
print(run(['id']),run(['systemctl','show','raon-vllm','-p','ActiveState,UnitFileState,User,FragmentPath,MainPID,WorkingDirectory,ExecMainStartTimestamp']))
pid=run(['systemctl','show','raon-vllm','-p','MainPID','--value'])
a=p.Path('/proc',pid,'cmdline').read_bytes().decode().strip('\0').split('\0')
print('argv', [x if i==0 or a[i-1] not in ['--api-key','--token'] and not x.startswith('sk-') else '[redacted]' for i,x in enumerate(a)])
for d in [p.Path.home(),p.Path.home()/'raon-vllm',p.Path('/opt')]:
 print(d,[(x.name,x.is_dir()) for x in d.iterdir()][:120])
print(run(['cat','/etc/os-release']),run(['df','-h','/dev/shm']),sp.run(['sudo','-n','true']).returncode)
