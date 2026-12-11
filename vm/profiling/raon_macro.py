"""Aggregate Raon scheduler, streaming and accounting observations on the VM."""
import json
import math
from collections import defaultdict


def percentile(values, p):
    values=sorted(v for v in values if v is not None)
    return values[max(0,math.ceil(len(values)*p)-1)] if values else None


def band(value, axis):
    if value is None:
        return "Unknown"
    bands=([(1023,"Under 1K"),(4095,"1K–4K"),(16383,"4K–16K"),(math.inf,"16K+")]
           if axis=="prompt" else [(1,"1"),(4,"2–4"),(8,"5–8"),(16,"9–16"),(math.inf,"17+")])
    return next(label for limit,label in bands if value<=limit)


def family(kind, op):
    name=(op or "").lower()
    if kind!="kernel": return "Memory transfers / fills"
    if "attn" in name or "attention" in name: return "Attention"
    if "moe" in name: return "Mixture of experts"
    if "gemm" in name or name in ("aten::mm","aten::addmm","aten::bmm","aten::matmul"): return "Matrix multiplication"
    if "norm" in name: return "Normalization"
    return "Other operations" if op else "Unattributed"


def load(db,start,end):
    reqs={}
    batches={}
    # Include gauge samples and all members of each in-window batch.
    for ts,step,payload,gpu,capture in db.execute("""SELECT b.ts,b.step,b.payload,
        (SELECT g.payload FROM event g WHERE g.kind='gpu' AND g.step=b.step LIMIT 1),
        (SELECT c.payload FROM event c WHERE c.kind='capture' AND c.step=b.step LIMIT 1)
        FROM event b WHERE b.kind='batch' AND b.ts>=? AND b.ts<? ORDER BY b.ts,b.id""",(start,end)):
        b=json.loads(payload)
        b.update(ts=ts,members=[],gpu=json.loads(gpu)["ms"] if gpu else None,ops={},captured=False)
        if capture:
            c=json.loads(capture)
            b["captured"]=c.get("status")=="recorded"
            groups=c.get("groups")
            if groups is None:
                groups=((r["kind"],r["name"],r.get("op"),1,r["us"]) for r in c.get("rows",[]))
            for kind,_,op,_,us in groups:
                k=family(kind,op)
                b["ops"][k]=b["ops"].get(k,0)+us/1000
        batches[step]=b
    # Include preceding observations for requests crossing the left boundary.
    sql="""WITH active AS (SELECT DISTINCT req FROM event WHERE req!='' AND ts>=? AND ts<?
        UNION SELECT source_id FROM accounting WHERE kind='request' AND ts>=? AND ts<?)
        SELECT e.req,e.kind,e.ts,e.mono,e.process,e.step,e.payload FROM active JOIN event e
        ON e.req=active.req WHERE e.ts<? ORDER BY e.ts,e.id"""
    for rid,kind,ts,mono,proc,step,payload in db.execute(sql,(start,end,start,end,end)):
        r=reqs.setdefault(rid,dict(id=rid,work="Raon chat",peak=None,chunks=[],waits=[],cache=[],scheduled=None))
        d=json.loads(payload)
        if kind=="enqueue": r.update(prompt=d.get("input"),enqueue=ts,anchor=(mono,proc))
        elif kind=="member":
            if r["scheduled"] is None:r["scheduled"]=(mono,proc)
            b=batches.get(step)
            if b:
                b["members"].append((rid,d))
                r["peak"]=max(r["peak"] or 0,b["running"])
        elif kind=="finish": r.update(finish=ts,output=d.get("output"),status=d.get("status"))
        elif kind=="backend": r.update(ended=ts,first=d.get("first"),duration=d.get("duration"),outcome=d.get("outcome"))
        elif kind=="stream_chunk":r["chunks"].append((ts,mono,proc,d["tokens"]))
        elif kind=="cache_lookup" and ts>=start:r["cache"].append(d)
        elif kind=="preempt" and ts>=start:r["waits"].append(kind)
    ledger=[]
    tasks=defaultdict(list)
    for kind,key,ts,cur,cost,success,work,task in db.execute("""SELECT a.kind,a.source_id,a.ts,a.currency,a.micros,a.success,d.workflow,d.task
        FROM accounting a LEFT JOIN accounting_dimension d USING(kind,source_id)
        WHERE (a.ts>=? AND a.ts<?) OR (a.kind='request' AND a.source_id IN
        (SELECT DISTINCT req FROM event WHERE req!='' AND ts>=? AND ts<?)) OR
        (d.task IN (SELECT source_id FROM accounting WHERE kind='task' AND ts>=? AND ts<?))""",(start,end,start,end,start,end)):
        work=work or ("Raon chat" if kind=="request" and key in reqs else "Unassigned workload")
        if kind=="request" and key in reqs:
            reqs[key]["work"]=work
            if task:tasks[task].append(reqs[key])
        if start<=ts<end:ledger.append(dict(kind=kind,key=key,ts=ts,cur=cur,cost=cost/1e6,success=success,work=work))
    for r in reqs.values():
        chunks=r["chunks"]
        r["speed"]=None
        if len(chunks)>1 and chunks[-1][2]==chunks[0][2] and chunks[-1][1]>chunks[0][1]:
            r["speed"]=sum(c[3] for c in chunks[1:])*1e9/(chunks[-1][1]-chunks[0][1])
    for a in ledger:
        linked=tasks[a["key"]] if a["kind"]=="task" else [reqs[a["key"]]] if a["key"] in reqs else []
        for k in ("prompt","peak"):a[k]=max((r[k] for r in linked if r.get(k) is not None),default=None)
    return reqs,list(batches.values()),ledger


def aggregate(data,start,end,work="",axis="prompt",group="",cur="",detail=False):
    reqs,batches,ledger=data
    def matches(r):
        return (not work or work==r["work"]) and (not group or band(r.get("prompt" if axis=="prompt" else "peak"),axis)==group)
    selected={key:r for key,r in reqs.items() if matches(r)}
    ledger=[a for a in ledger if matches(a)]
    charges=[a for a in ledger if a["kind"]=="request" and a["cur"]==cur]
    tasks=[a for a in ledger if a["kind"]=="task" and a["cur"]==cur]
    all_tasks=[a for a in ledger if a["kind"]=="task"]
    successes=sum(a["success"] for a in tasks)
    back=[r for r in selected.values() if start<=r.get("ended",-1)<end]
    done=[r for r in selected.values() if start<=r.get("finish",-1)<end and r.get("status") in ("FINISHED_STOPPED","FINISHED_LENGTH_CAPPED")]
    timed=[r["first"] for r in back if r["first"] is not None]
    speeds=[r["speed"] for r in done if r["speed"] is not None]
    summary=dict(tasks=sum(a["success"] for a in all_tasks) if all_tasks else None,taskCount=len(all_tasks),
        spend=sum(a["cost"] for a in charges) if charges else None,charges=len(charges),
        unitCost=sum(a["cost"] for a in tasks)/successes if successes else None,costTasks=len(tasks),
        first=percentile(timed,.5),p95=percentile(timed,.95),timed=len(timed),speed=percentile(speeds,.5),
        p10=percentile(speeds,.1),rated=len(speeds),work=len(done),tokens=sum(r["output"] or 0 for r in done))
    if not detail:return summary
    series=[dict(at=start+i*(end-start)/24,arrivals=0,completed=0,tokens=0,spend=0,tasks=0,taskCost=0,success=0,
                 running=None,waiting=None,first=[],speed=[],kv=None) for i in range(24)]
    def point(ts):return series[min(23,int((ts-start)*24/(end-start)))]
    for r in selected.values():
        if start<=r.get("enqueue",-1)<end:point(r["enqueue"])["arrivals"]+=1
    for r in back:
        if r["first"] is not None:point(r["ended"])["first"].append(r["first"])
    for r in done:
        p=point(r["finish"]);p["completed"]+=1;p["tokens"]+=r["output"] or 0
        if r["speed"] is not None:p["speed"].append(r["speed"])
    for a in charges: point(a["ts"])["spend"]+=a["cost"]
    for a in all_tasks: point(a["ts"])["tasks"]+=a["success"]
    for a in tasks:
        p=point(a["ts"]);p["taskCost"]+=a["cost"];p["success"]+=a["success"]
    ops=defaultdict(float);attention=defaultdict(list);cache=defaultdict(lambda:[0,0])
    steps=covered=prefill=decode=0
    widths=[];gpu=[];queues=[];gaps=[]
    for b in batches:
        members=[d for rid,d in b["members"] if rid in selected]
        if not members:continue
        steps+=1;covered+=int(b["captured"]);widths.append(b["width"])
        if b["gpu"] is not None:gpu.append(b["gpu"])
        for d in members:
            prefill+=d["prefill"];decode+=d["tokens"]-d["prefill"]
        p=point(b["ts"])
        for k in ("running","waiting","kv"):p[k]=max(p[k] or 0,b[k])
        for op,ms in b["ops"].items():ops[op]+=ms
        # Only single-member batches permit unambiguous context attribution.
        if b["width"]==1 and b["captured"] and members[0].get("context") is not None and "Attention" in b["ops"]:
            phase="Prefill" if members[0]["prefill"] else "Decode"
            attention[phase+" · "+band(members[0]["context"],"prompt")].append(b["ops"]["Attention"])
    for r in selected.values():
        a=r.get("anchor");s=r["scheduled"]
        if a and s and a[1]==s[1] and start<=r["enqueue"]<end:queues.append(max(0,(s[0]-a[0])/1e6))
        for d in r["cache"]:
            row=cache[band(r.get("prompt"),"prompt")];row[0]+=d["hits"];row[1]+=d["eligible"]
        for a,b in zip(r["chunks"],r["chunks"][1:]):
            if a[2]==b[2] and start<=b[0]<end:gaps.append((b[1]-a[1])/1e6)
    for p in series:
        p["p95"]=percentile(p["first"],.95);p["first"]=percentile(p["first"],.5)
        p["speed"]=percentile(p["speed"],.5);p["unitCost"]=p["taskCost"]/p["success"] if p["success"] else None
        p["flow"]=p["tokens"]*24000/(end-start)
    return dict(summary=summary,series=series,ops=sorted(ops.items(),key=lambda x:-x[1]),steps=steps,covered=covered,
        prefill=prefill,decode=decode,width=percentile(widths,.5),gpu=percentile(gpu,.5),queue=percentile(queues,.95),
        gaps=percentile(gaps,.95),preemptions=sum(len(r["waits"]) for r in selected.values()),
        cache=[[k,h,n] for k,(h,n) in cache.items()],attention=[[k,percentile(v,.5),len(v)] for k,v in attention.items()])


def dashboard(db,start,end,work,axis,group,currency):
    data=load(db,start,end)
    prev=load(db,start-(end-start),start)
    currencies=sorted({a["cur"] for a in data[2]+prev[2]})
    cur=currency or next(iter(currencies),"")
    works=sorted({r["work"] for r in data[0].values()}|{a["work"] for a in data[2]})
    bands=["Under 1K","1K–4K","4K–16K","16K+","Unknown"] if axis=="prompt" else ["1","2–4","5–8","9–16","17+","Unknown"]
    return dict(start=start,end=end,currency=cur,currencies=currencies,
        current=aggregate(data,start,end,work,axis,group,cur,True),
        previous=aggregate(prev,start-(end-start),start,work,axis,group,cur),
        workloads=[[w,aggregate(data,start,end,w,cur=cur)] for w in works],
        bands=[[b,aggregate(data,start,end,work,axis,b,cur)] for b in bands])
