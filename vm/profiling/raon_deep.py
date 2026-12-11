"""Kineto CPU/operator and CUDA activity capture for traced worker forwards."""
import contextlib
import json
import logging
import math
import os
import tempfile
from collections import defaultdict


def setting(key, default):
    try:
        return max(0, int(os.environ.get(key, default)))
    except ValueError:
        return 0


EVERY = setting("RAON_PROFILE_EVERY", 0)
LIMIT = setting("RAON_PROFILE_MAX_CAPTURES", 1)
seen = captures = 0


def activities(trace):
    operators = defaultdict(list)
    for event in trace["traceEvents"]:
        args = event.get("args", {})
        if event.get("cat") == "cpu_op" and "External id" in args:
            operators[args["External id"]].append(event)
    rows = []
    for event in trace["traceEvents"]:
        if event.get("ph") != "X" or event.get("cat") not in ("kernel", "gpu_memcpy", "gpu_memset"):
            continue
        args = event.get("args", {})
        matches = operators.get(args.get("External id"), [])
        op = matches[0] if len(matches) == 1 else {}
        if not all(isinstance(event.get(k), (int, float)) and math.isfinite(event[k]) for k in ("ts", "dur")) or event["dur"] < 0:
            continue
        rows.append(dict(kind=event["cat"], name=event["name"], op=op.get("name"),
                         dims=op.get("args", {}).get("Input Dims"), types=op.get("args", {}).get("Input type"),
                         ts=event["ts"], us=event["dur"], stream=args.get("stream"), device=args.get("device"),
                         correlation=args.get("correlation"), grid=args.get("grid"), block=args.get("block")))
    return rows


@contextlib.contextmanager
def sample(step, emit):
    global seen, captures
    seen += 1
    diagnostic=step.startswith("diagnostic-")
    if not diagnostic and (not EVERY or (LIMIT and captures >= LIMIT) or (seen - 1) % EVERY):
        yield
        return
    if not diagnostic:
        captures += 1
    try:
        from torch.profiler import profile, ProfilerActivity
        profiler = profile(activities=[ProfilerActivity.CPU, ProfilerActivity.CUDA], record_shapes=True)
        profiler.start()
    except Exception:
        logging.exception("Unable to start diagnostic capture")
        emit("capture", step=step, status="start_failed", rows=[])
        yield
        return
    try:
        yield
    finally:
        try:
            profiler.stop()
            with tempfile.TemporaryDirectory() as directory:
                path = os.path.join(directory, "trace.json")
                profiler.export_chrome_trace(path)
                with open(path) as trace:
                    rows = activities(json.load(trace))
            emit("capture", step=step, status="recorded" if rows else "empty", rows=rows)
        except Exception:
            logging.exception("Unable to read diagnostic capture")
            emit("capture", step=step, status="read_failed", rows=[])
