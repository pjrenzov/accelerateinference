"""Load observed request charges and completed business tasks from trusted JSONL."""
import hashlib
import json
import re
import sys
from raon_profile import connect, SCHEMA, PATTERN


def record(obj):
    kind = obj["kind"]
    key = obj["id"]
    if kind not in ("request", "task") or not isinstance(key, str) or not key:
        raise ValueError("expected a request or business task identifier")
    if kind == "request" and not PATTERN.fullmatch(key):
        raise ValueError("expected a Raon request identifier")
    ts, micros, currency = obj["ended_ms"], obj["cost_micros"], obj["currency"]
    if any(type(v) is not int or v < 0 for v in (ts, micros)) or not re.fullmatch("[A-Z]{3}", currency):
        raise ValueError("expected UTC epoch milliseconds, nonnegative integer cost and currency code")
    if kind == "task" and type(obj.get("success")) is not bool:
        raise ValueError("expected a terminal business task outcome")
    source_id = PATTERN.fullmatch(key)[1] if kind == "request" else hashlib.sha256(key.encode()).hexdigest()
    return kind, source_id, ts, currency, micros, obj["success"] if kind == "task" else None


if __name__ == "__main__":
    db = connect()
    db.executescript(SCHEMA)
    with db:
        for line in sys.stdin:
            if not line.strip():
                continue
            obj=json.loads(line)
            row=record(obj)
            workflow=obj.get("workflow")
            task=obj.get("task_id")
            if workflow is not None and (not isinstance(workflow,str) or not 1<=len(workflow.strip())<=120):
                raise ValueError("Expected a short workload name")
            db.execute("INSERT OR REPLACE INTO accounting VALUES(?,?,?,?,?,?)",row)
            db.execute("INSERT OR REPLACE INTO accounting_dimension VALUES(?,?,?,?)",
                       (row[0],row[1],workflow.strip() if workflow else None,hashlib.sha256(task.encode()).hexdigest() if task else None))
