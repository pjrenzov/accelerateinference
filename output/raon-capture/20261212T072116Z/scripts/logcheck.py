"""Persist allowlisted effective-setting checks and trace errors, without service log lines."""
import json
import re
import sys
from pathlib import Path

s = sys.stdin.read()
patterns = dict(fork='7dcdc8a35',context='max_seq_len=100128',budget='max_num_batched_tokens=4096',
                nvfp4='MarlinNvFp4LinearKernel',device='device_config=cuda',prefix='enable_prefix_caching=True',
                async_scheduling=r"(?:'async_scheduling': True|async_scheduling=True)",
                chunked_prefill='Chunked prefill is enabled',sequence_slots=r"'max_num_seqs': 256",
                gpu_memory_utilization=r"'gpu_memory_utilization': 0\.78")
checks = {k:bool(re.search(pattern,s)) for k,pattern in patterns.items()}
issues = {k:s.lower().count(k) for k in ('raon profiling dropped','unable to start diagnostic capture','unable to read diagnostic capture')}
capacity = re.search(r'GPU KV cache size: ([\d,]+) tokens',s)
Path(sys.argv[1]).write_text(json.dumps(dict(checks=checks,errors=issues,estimated_kv_token_capacity=int(capacity[1].replace(',','')) if capacity else None),indent=2))
assert all(checks[k] for k in ('fork','context','budget','nvfp4','device')), checks
