"""Buffered, process-local capture for the Raon prototype. No prompt payloads."""
import contextlib
import hashlib
import zlib
import json
import logging
import os
import queue
import re
import sqlite3
import threading
import time
import uuid

DB = os.path.expanduser("~/raon-vllm/profiling.sqlite")
PATTERN = re.compile(r"(?:chatcmpl-)?(rp[0-9a-f]{32})(?:-[0-9a-f]+)?$")
SCHEMA = """
CREATE TABLE IF NOT EXISTS event(
 id INTEGER PRIMARY KEY, ts INTEGER, mono INTEGER, process TEXT,
 kind TEXT, req TEXT, step TEXT, payload TEXT
);
CREATE TABLE IF NOT EXISTS capture_raw(event_id INTEGER PRIMARY KEY, compressed BLOB NOT NULL);
CREATE INDEX IF NOT EXISTS event_time ON event(ts);
CREATE INDEX IF NOT EXISTS event_step ON event(step,kind);
CREATE INDEX IF NOT EXISTS event_req ON event(req,kind);
CREATE INDEX IF NOT EXISTS event_kind_time ON event(kind,ts);
CREATE TABLE IF NOT EXISTS accounting_dimension(
 kind TEXT,source_id TEXT,workflow TEXT,task TEXT,PRIMARY KEY(kind,source_id)
);
CREATE TABLE IF NOT EXISTS accounting(
 kind TEXT, source_id TEXT, ts INTEGER, currency TEXT, micros INTEGER,
 success INTEGER, PRIMARY KEY(kind,source_id)
);
CREATE TABLE IF NOT EXISTS counter_run(id INTEGER PRIMARY KEY,sha TEXT UNIQUE,at INTEGER,workload TEXT);
CREATE INDEX IF NOT EXISTS counter_time ON counter_run(at);
CREATE TABLE IF NOT EXISTS counter_value(run INTEGER,launch TEXT,kernel TEXT,metric TEXT,unit TEXT,value TEXT);
CREATE INDEX IF NOT EXISTS counter_run_values ON counter_value(run);
CREATE INDEX IF NOT EXISTS accounting_time ON accounting(ts);
"""
_state = None
_lock = threading.Lock()


def connect():
    db = sqlite3.connect(DB, timeout=5)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=NORMAL")
    return db


def insert_events(db, batch):
    insert="INSERT INTO event(ts,mono,process,kind,req,step,payload) VALUES(?,?,?,?,?,?,?)"
    for row in batch:
        if row[3] != "capture":
            db.execute(insert,row)
            continue
        data=json.loads(row[-1])
        activities=data.pop("rows")
        groups={}
        for r in activities:
            key=(r["kind"],r["name"],r.get("op"))
            counts=groups.setdefault(key,[0,0.0])
            counts[0]+=1
            counts[1]+=r["us"]
        data.update(count=len(activities), groups=[[*k,*v] for k,v in groups.items()])
        event_id=db.execute(insert,(*row[:-1],json.dumps(data,separators=(",",":")))).lastrowid
        blob=zlib.compress(json.dumps(activities,separators=(",",":")).encode(),1)
        db.execute("INSERT INTO capture_raw VALUES(?,?)",(event_id,blob))


def writer(state):
    db = connect()
    db.executescript(SCHEMA)
    while True:
        batch = [state["q"].get()]
        time.sleep(.05)
        while len(batch) < 4000:
            try:
                batch.append(state["q"].get_nowait())
            except queue.Empty:
                break
        try:
            with db:
                insert_events(db,batch)
        except sqlite3.Error:
            logging.exception("Raon profiling dropped %d rows", len(batch))


def emit(kind, req="", step="", **payload):
    global _state
    if req:
        match = PATTERN.fullmatch(req)
        if not match:
            return
        req = match[1]
    if _state is None or _state["pid"] != os.getpid():
        with _lock:
            if _state is None or _state["pid"] != os.getpid():
                _state = dict(pid=os.getpid(), uid=uuid.uuid4().hex, q=queue.Queue(32768), dropped=0)
                threading.Thread(target=writer, args=(_state,), daemon=True).start()
    try:
        if _state["dropped"]:
            payload["dropped_before"] = _state["dropped"]
        _state["q"].put_nowait((time.time_ns()//1000000,time.monotonic_ns(),_state["uid"],
                                kind,req,step,json.dumps(payload,separators=(",",":"))))
        _state["dropped"] = 0
    except queue.Full:
        _state["dropped"] += 1


def scheduled(scheduler, output):
    members = {}
    for rid, n in output.num_scheduled_tokens.items():
        if PATTERN.fullmatch(rid):
            req = scheduler.requests[rid]
            remain = max(0, req.num_prompt_tokens - req.num_computed_tokens)
            members[rid] = [n, min(n, remain),req.num_computed_tokens+n]
    if not members:
        return
    step = uuid.uuid4().hex
    # A service-local marker selects one diagnostic request, including shared batches.
    for rid in members:
        canonical=PATTERN.fullmatch(rid)[1]
        if canonical.startswith("rpfeed") and os.path.isfile(os.path.join(os.path.dirname(DB),"diagnostic-"+canonical)):
            step="diagnostic-"+step
            break
    output.raon_profile_step = step
    running, waiting = scheduler.get_request_counts() if hasattr(scheduler, "get_request_counts") else (len(scheduler.running),len(scheduler.waiting)+len(scheduler.skipped_waiting))
    emit("batch", step=step, running=running, waiting=waiting, kv=scheduler.kv_cache_manager.usage,
         width=len(output.num_scheduled_tokens), tokens=output.total_num_scheduled_tokens)
    for rid,(n,prefill,context) in members.items():
        emit("member",rid,step,tokens=n,prefill=prefill,context=context)


_last_wait = {}
def deferred(req, reason):
    key = req.request_id
    if not PATTERN.fullmatch(key) or _last_wait.get(key)==reason:
        return
    _last_wait[key]=reason
    emit("wait",key,reason=reason)


def finished(req):
    _last_wait.pop(req.request_id,None)
    emit("finish",req.request_id,status=req.status.name,output=req.num_output_tokens)


_gpuq = None
def gpu_writer(q, device, gpu):
    import torch
    torch.cuda.set_device(device)
    while True:
        step, a, b = q.get()
        while not b.query():
            time.sleep(.002)
        emit("gpu",step=step,ms=a.elapsed_time(b),gpu=gpu)


@contextlib.contextmanager
def execute(step):
    global _gpuq
    if not step:
        yield
        return
    import torch
    if _gpuq is None:
        device = torch.cuda.current_device()
        gpu = str(torch.cuda.get_device_properties(device).uuid)
        _gpuq = queue.Queue(4096)
        threading.Thread(target=gpu_writer,args=(_gpuq,device,gpu),daemon=True).start()
    a,b = torch.cuda.Event(enable_timing=True),torch.cuda.Event(enable_timing=True)
    import raon_deep
    with raon_deep.sample(step, emit):
        a.record()
        try:
            yield
        finally:
            b.record()
        try:
            _gpuq.put_nowait((step,a,b))
        except queue.Full:
            emit("gpu_drop",step=step)


def routes(app):
    from fastapi import HTTPException, Request
    import hmac
    def auth(request):
        key=os.environ.get("VLLM_API_KEY")
        if not key or not hmac.compare_digest(request.headers.get("authorization",""),"Bearer "+key):
            raise HTTPException(401)
    @app.post("/v1/internal/profile")
    async def ingest(request: Request):
        auth(request)
        row=await request.json()
        if not PATTERN.fullmatch(row.get("id","")):
            raise HTTPException(400)
        timings={k: v for k,v in row.items() if k in ("first","duration","ssh","channel") and isinstance(v,(int,float)) and 0<=v<3600000}
        emit("backend",row["id"],outcome=str(row.get("outcome",""))[:20],**timings)
        return {"ok":True}
    @app.get("/v1/internal/profile")
    def read(request: Request, start:int,end:int,after:int=0,capture:int=0,offset:int=0,report:int=0,trace:str="",macro:int=0,work:str="",axis:str="prompt",group:str="",currency:str=""):
        auth(request)
        if start<0 or end<=start or end-start>86400000 or min(after,capture,offset,report)<0:
            raise HTTPException(400)
        with contextlib.closing(connect()) as db:
            db.executescript(SCHEMA)
            db.execute("BEGIN")
            if macro:
                if axis not in ("prompt","concurrency") or len(work)>120 or len(group)>32 or len(currency)>3:
                    raise HTTPException(400)
                from raon_macro import dashboard
                return dashboard(db,start,end,work,axis,group,currency)
            if trace:
                if not re.fullmatch(r"[0-9a-f]{10}",trace):
                    raise HTTPException(400)
                db.create_function("req_alias",1,lambda req:hashlib.sha256(req.encode()).hexdigest()[:10])
                matches=db.execute("""SELECT c.id,b.ts,b.step,json_extract(c.payload,'$.status'),
                    coalesce(json_extract(c.payload,'$.count'),json_array_length(c.payload,'$.rows')),
                    json_extract(m.payload,'$.prefill'),json_extract(b.payload,'$.width')
                    FROM event m JOIN event b ON m.step=b.step AND b.kind='batch'
                    LEFT JOIN event c ON c.step=m.step AND c.kind='capture'
                    WHERE m.kind='member' AND m.ts BETWEEN ? AND ? AND req_alias(m.req)=?
                    ORDER BY b.ts,b.id LIMIT 21 OFFSET ?""",(start,end,trace,offset)).fetchall()
                return dict(batches=matches[:20],more=len(matches)>20)
            if report:
                if not db.execute("SELECT 1 FROM counter_run WHERE id=? AND at BETWEEN ? AND ?",(report,start,end)).fetchone():
                    raise HTTPException(404)
                values=db.execute("""SELECT launch,kernel,metric,unit,value FROM counter_value
                    WHERE run=? ORDER BY rowid LIMIT 101 OFFSET ?""",(report,offset)).fetchall()
                return dict(rows=values[:100],more=len(values)>100)
            if capture:
                activity=db.execute("""SELECT c.payload FROM event c JOIN event b ON b.step=c.step
                    AND b.kind='batch' WHERE c.kind='capture' AND c.id=? AND b.ts BETWEEN ? AND ?""",
                    (capture,start,end)).fetchone()
                if not activity:
                    raise HTTPException(404)
                payload=json.loads(activity[0])
                if "rows" in payload:
                    rows=payload["rows"]
                else:
                    compressed=db.execute("SELECT compressed FROM capture_raw WHERE event_id=?",(capture,)).fetchone()
                    rows=json.loads(zlib.decompress(compressed[0]))
                return dict(rows=rows[offset:offset+100],total=len(rows))
            # Interval summaries cover every batch; detailed lanes are bounded.
            bucket=max(1000,(end-start)//60)
            buckets=db.execute("""SELECT (ts-?)/?, count(*),sum(json_extract(payload,'$.tokens')),
                max(json_extract(payload,'$.waiting')),max(json_extract(payload,'$.running')),
                max(json_extract(payload,'$.kv')),sum(json_extract(payload,'$.width')>1)
                FROM event WHERE kind='batch' AND ts BETWEEN ? AND ? GROUP BY 1""",(start,bucket,start,end)).fetchall()
            ids=[r[0] for r in db.execute("""SELECT req FROM event WHERE req!='' AND ts BETWEEN ? AND ?
                  GROUP BY req ORDER BY max(ts) DESC LIMIT 80""",(start,end))]
            rows=[]
            if ids:
                slots=','.join('?'*len(ids))
                rows=db.execute(f"""SELECT kind,req,ts,mono,process,payload FROM event WHERE req IN ({slots})
                    AND kind!='member' AND ts<=? ORDER BY ts,id""",(*ids,end)).fetchall()
                rows+=db.execute(f"""SELECT 'phase',req,min(ts),min(mono),process,
                    json_object('prefill',json_extract(payload,'$.prefill')>0,'last',max(ts),'steps',count(*),
                    'tokens',sum(json_extract(payload,'$.tokens'))) FROM event WHERE kind='member'
                    AND req IN ({slots}) AND ts<=? GROUP BY req,json_extract(payload,'$.prefill')>0,process""",(*ids,end)).fetchall()
            batches=db.execute("""WITH b AS (SELECT id,ts,step,payload FROM event WHERE kind='batch'
                AND ts BETWEEN ? AND ? AND id>? ORDER BY id DESC LIMIT 120)
                SELECT b.id,b.ts,b.step,b.payload,(SELECT group_concat(req) FROM event WHERE step=b.step AND kind='member'),
                (SELECT payload FROM event WHERE step=b.step AND kind='gpu' LIMIT 1)
                FROM b ORDER BY b.id""",(start,end,after)).fetchall()
            # Cohort by backend completion. Engine finish can precede the window.
            bounds=[100,250,500,1000,2500,5000,10000]
            responses="""WITH responses AS (SELECT req,json_extract(payload,'$.first') AS first,
                json_extract(payload,'$.duration') AS duration,json_extract(payload,'$.outcome') AS outcome
                FROM event WHERE kind='backend' AND ts BETWEEN ? AND ?) """
            timed=responses+""", ranked AS (SELECT first,row_number() OVER(ORDER BY first) AS rank,
                count(*) OVER() AS n FROM responses WHERE first IS NOT NULL) """
            p50,p95=db.execute(timed+"""SELECT max(CASE WHEN rank=(n+1)/2 THEN first END),
                max(CASE WHEN rank=(n*95+99)/100 THEN first END) FROM ranked""",(start,end)).fetchone()
            hist=[0]*(len(bounds)+1)
            cases=" ".join(f"WHEN first<{bound} THEN {i}" for i,bound in enumerate(bounds))
            for i,count in db.execute(responses+f"""SELECT CASE {cases} ELSE {len(bounds)} END,count(*)
                FROM responses WHERE first IS NOT NULL GROUP BY 1""",(start,end)):
                hist[i]=count
            completed,resolved,rated,rate=db.execute(responses+""", rates AS (SELECT outcome,
                CASE WHEN outcome='complete' AND duration>0 THEN
                  (SELECT json_extract(f.payload,'$.output') FROM event f WHERE f.req=r.req
                   AND f.kind='finish' ORDER BY f.id DESC LIMIT 1)*1000.0/duration END AS speed
                FROM responses r) SELECT count(CASE WHEN outcome='complete' THEN 1 END), count(*),
                count(speed),avg(speed) FROM rates""",(start,end)).fetchone()
            count=db.execute("SELECT count(*) FROM event WHERE kind='enqueue' AND ts BETWEEN ? AND ?",(start,end)).fetchone()[0]
            metrics=dict(p50=p50,p95=p95,bounds=bounds,histogram=hist,count=count,timed=sum(hist),
                         completed=completed,responses=resolved,rated=rated,outputRate=rate)
            # Match the window by batch execution, independent of writer flush order.
            capture_cte="""WITH selected AS (SELECT c.payload FROM event b JOIN event c
                ON c.step=b.step AND c.kind='capture'
                WHERE b.kind='batch' AND b.ts BETWEEN ? AND ?) """
            captures=db.execute(capture_cte+"""SELECT json_extract(payload,'$.status'),count(*)
                FROM selected GROUP BY 1""",(start,end)).fetchall()
            grouped=capture_cte.rstrip()+""", g AS (
                SELECT json_extract(r.value,'$[0]') kind,json_extract(r.value,'$[1]') name,json_extract(r.value,'$[2]') op,json_extract(r.value,'$[3]') calls,json_extract(r.value,'$[4]') us
                FROM selected,json_each(payload,'$.groups') r
                UNION ALL SELECT json_extract(r.value,'$.kind'),json_extract(r.value,'$.name'),json_extract(r.value,'$.op'),1,json_extract(r.value,'$.us')
                FROM selected,json_each(payload,'$.rows') r) """
            kernels=db.execute(grouped+"""SELECT kind,name,op,sum(calls),sum(us) FROM g GROUP BY 1,2,3
                ORDER BY 5 DESC LIMIT 101""",(start,end)).fetchall() if captures else []
            operators=db.execute(grouped+"""SELECT kind,op,sum(calls),sum(us) FROM g GROUP BY 1,2
                ORDER BY 4 DESC""",(start,end)).fetchall() if captures else []
            samples=db.execute("""SELECT c.id,b.ts,b.step,json_extract(c.payload,'$.status'),
                coalesce(json_extract(c.payload,'$.count'),json_array_length(c.payload,'$.rows')) FROM event c JOIN event b ON b.step=c.step
                AND b.kind='batch' WHERE c.kind='capture' AND b.ts BETWEEN ? AND ?
                ORDER BY b.ts DESC LIMIT 20""",(start,end)).fetchall() if captures else []
            costs=db.execute("""SELECT kind,currency,count(*),sum(micros),sum(success)
                FROM accounting WHERE ts BETWEEN ? AND ? GROUP BY kind,currency""",(start,end)).fetchall()
            charges=db.execute("""WITH ranked AS (SELECT source_id,currency,micros,
                row_number() OVER(PARTITION BY currency ORDER BY micros DESC,ts DESC,source_id) AS rank
                FROM accounting WHERE kind='request' AND ts BETWEEN ? AND ?)
                SELECT source_id,currency,micros,
                (SELECT json_extract(payload,'$.input') FROM event WHERE kind='enqueue' AND req=source_id ORDER BY id DESC LIMIT 1),
                (SELECT json_extract(payload,'$.output') FROM event WHERE kind='finish' AND req=source_id ORDER BY id DESC LIMIT 1)
                FROM ranked WHERE rank<=10 ORDER BY currency,rank""",(start,end)).fetchall()
            reports=db.execute("SELECT id,at,workload,sha FROM counter_run WHERE at BETWEEN ? AND ? ORDER BY at DESC LIMIT 20",(start,end)).fetchall()
            return dict(operators=operators,charges=charges,reports=reports,costs=costs,samples=samples,bucket=bucket,buckets=buckets,events=rows,batches=batches,metrics=metrics,stats=[],
                        limited=False,captures=captures,kernels=kernels[:100],kernelLimit=len(kernels)>100)
