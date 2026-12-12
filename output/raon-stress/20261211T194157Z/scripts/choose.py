"""Nominate one repeatable warm workload near the service target."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
selected = root / "random-incident.json"
if selected.exists():
    print(selected.read_text())
    raise SystemExit

candidates = []
for path in sorted((root / "results/standard").glob("random-*/summary.json")):
    other = root / "results/randomprof" / path.parent.name / path.name
    if not other.exists():
        continue
    base, prof = [json.loads(p.read_text()) for p in (path, other)]
    if any(s["completed"] != s["users"] or s["p95"] is None for s in (base, prof)):
        continue
    if min(base["p95"], prof["p95"]) <= 1 or max(base["p95"], prof["p95"]) > 1.7:
        continue
    if base["mode"] != "private":
        continue
    rank = abs(base["p95"] - 1.10) + abs(prof["p95"] - 1.10)
    candidates.append((rank, base, prof, other.parent))
if not candidates:
    raise RuntimeError("No complete matched private case in the nomination window")
_, base, prof, folder = min(candidates, key=lambda row: row[0])
requests = json.loads((folder / "requests.json").read_text())
slow = min(requests, key=lambda r: abs(r["first"] - r["sent"] - prof["p95"]))
record = dict(trial=int(base["tag"].split("-")[1]), trace_index=slow["index"],
              base_p95=base["p95"], prof_p95=prof["p95"],
              candidates=[(row[1]["tag"],row[1]["p95"],row[2]["p95"]) for row in candidates])
selected.write_text(json.dumps(record, indent=2))
print(record, flush=True)
