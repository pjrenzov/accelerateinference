"""Check that the original service owns the GPU and experiment resources are inactive."""
import json
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
id = root.name.lower()
def output(*cmd):
    return subprocess.run(cmd,text=True,capture_output=True).stdout.strip()
service = output('systemctl','is-active','raon-vllm')
enabled = output('systemctl','is-enabled','raon-vllm')
daemon = output('systemctl','is-active',f'raon-evidence-{id}-docker.service')
timer = output('systemctl','is-active',f'raon-evidence-{id}-guard.timer')
pids = output('nvidia-smi','--query-compute-apps=pid','--format=csv,noheader').splitlines()
assert service=='active' and enabled=='enabled' and timer=='inactive' and daemon=='inactive'
assert pids and all('/raon-vllm.service' in (Path('/proc')/pid/'cgroup').read_text() for pid in pids)
assert not output('ss','-Hln','sport = :18001')
check = json.loads((root/'restoration.json').read_text())
assert check['stream_completed'] and check['visible_content']
(root/'cleanup-state.json').write_text(json.dumps(dict(original_service=service,unit_file=enabled,
    test_listener_present=False,temporary_daemon=daemon,restoration_timer=timer,all_gpu_jobs_belong_to_original_service=True,
    authenticated_stream_check='restoration.json'),indent=2)+'\n')
