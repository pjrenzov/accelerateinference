import { createHash } from "node:crypto";
import { profileRequest } from "./trace.js";

const alias = id => createHash("sha256").update(id).digest("hex").slice(0, 10);
function percentile(values, p) {
  if (!values.length) return null;
  values.sort((a,b) => a-b);
  return values[Math.ceil(values.length*p)-1];
}

export function summarize(raw, start, end) {
  const lanes = new Map();
  for (const [kind,id,ts,mono,process,json] of raw.events) {
    if (!lanes.has(id)) lanes.set(id, { id: alias(id), at: ts, phases: [], waits: [] });
    const lane = lanes.get(id), data = JSON.parse(json);
    if (kind === "ingress" && data.session) lane.session = alias(data.session);
    if (kind === "enqueue") Object.assign(lane,{input:data.input, enqueue:ts, anchor:{mono,process}});
    if (kind === "render") lane.render = data.ms;
    if (kind === "phase") {
      lane.phases.push({ label:data.prefill?"Prefill":"Decode", start:ts, end:data.last, steps:data.steps });
      if (lane.anchor?.process === process) {
        const elapsed = (mono-lane.anchor.mono)/1e6;
        lane.queue = Math.min(lane.queue ?? Infinity, Math.max(0,elapsed));
      }
    }
    if (kind === "preempt") lane.waits.push("preempted");
    if (kind === "wait") lane.waits.push(data.reason);
    if (kind === "backend") Object.assign(lane,{first:data.first,duration:data.duration,ssh:data.ssh,channel:data.channel,outcome:data.outcome});
    if (kind === "finish") Object.assign(lane,{finish:ts,output:data.output,status:data.status});
  }
  const requests = [...lanes.values()].map(({anchor,...lane}) => lane).sort((a,b)=>b.at-a.at);
  const stats = raw.stats.map(([,kind,,,,payload]) => ({kind,...JSON.parse(payload)}));
  const first = stats.filter(s=>s.kind==="backend" && Number.isFinite(s.first)).map(s=>s.first);
  const responses = stats.filter(s => s.kind === "backend");
  const completed = responses.filter(s => s.outcome === "complete");
  const rated = completed.filter(s => Number.isFinite(s.output) && s.output >= 0 && s.duration > 0);
  const bounds = [100, 250, 500, 1000, 2500, 5000, 10000];
  const histogram = Array(bounds.length + 1).fill(0);
  for (const value of first) {
    const index = bounds.findIndex(bound => value < bound);
    histogram[index < 0 ? bounds.length : index]++;
  }
  const analysis = {
    operators: raw.operators ?? [],
    charges:(raw.charges??[]).map(([id,...details])=>[alias(id),...details]),
    reports:raw.reports??[], costs: raw.costs??[], histogram, bounds, responses: responses.length, completed: completed.length,
    rated: rated.length, outputRate: rated.length
      ? rated.reduce((sum,s) => sum + s.output * 1000 / s.duration, 0) / rated.length : null,
    samples:(raw.samples??[]).map(([id,at,step,status,count])=>({id,at,step:alias(step),status,count})),
    captures: raw.captures ?? [], kernels: raw.kernels ?? [], kernelLimit: raw.kernelLimit ?? false
  };
  const metrics=raw.metrics;
  if (metrics) {
    for (const key of ["histogram","bounds","responses","completed","rated","outputRate"]) analysis[key]=metrics[key];
  }
  return {start,end,analysis,limited:raw.limited,requests, count:metrics?.count ?? stats.filter(s=>s.kind==="enqueue").length,
    p50:metrics ? metrics.p50 : percentile([...first],.5),p95:metrics ? metrics.p95 : percentile(first,.95), timed:metrics?.timed ?? first.length, bucket:raw.bucket,
    buckets:raw.buckets.map(([i,steps,tokens,waiting,running,kv,shared])=>({at:start+i*raw.bucket,steps,tokens,waiting,running,kv,shared})),
    batches:raw.batches.map(([cursor,at,id,payload,members,gpu])=>({cursor,at,id:alias(id),...JSON.parse(payload),
      members:(members||"").split(",").filter(Boolean).map(alias),gpu:gpu?JSON.parse(gpu):null}))};
}

export function profiling(mode) {
  return { async fetch(request) {
    if(request.method!=="GET") return new Response(null,{status:405,headers:{Allow:"GET"}});
    const q=new URL(request.url).searchParams;
    const end=Number(q.get("to")??Date.now()), start=Number(q.get("from")??end-3600000);
    const after=mode==="live"?Number(q.get("after")??0):0;
    const trace=q.get("trace")??"";
    if(trace && !/^[0-9a-f]{10}$/.test(trace)) return Response.json({error:"Invalid trace"},{status:400});
    const report=Number(q.get("report")??0),capture=Number(q.get("capture")??0),offset=Number(q.get("offset")??0);
    if (![end,start,after,capture,offset,report].every(Number.isSafeInteger)||Math.min(after,capture,offset,report)<0||start<0||end<=start||end-start>86400000)
      return Response.json({error:"Choose a time window of up to 24 hours."},{status:400});
    try {
      const upstream=await profileRequest("GET", new URLSearchParams({start,end,after,capture,offset,report,trace}).toString());
      if(!upstream.ok) throw Error();
      const raw=await upstream.json();
      if(trace) {
        if(!Array.isArray(raw.batches) || typeof raw.more!=="boolean") throw Error();
        return Response.json({more:raw.more,batches:raw.batches.map(([id,at,step,status,count,prefill,width])=>({id,at,step:alias(step),status,count,prefill,width}))},{headers:{"Cache-Control":"no-store"}});
      }
      if ((report || capture) && !Array.isArray(raw.rows)) throw Error();
      return Response.json((capture || report) ? {rows:raw.rows,total:raw.total,more:raw.more} : summarize(raw, start,end),{headers:{"Cache-Control":"no-store"}});
    } catch { return Response.json({error:"Profiling data is temporarily unavailable."},{status:503}); }
  }};
}
