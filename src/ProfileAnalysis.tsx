import { useEffect, useState } from "react";
type Kernel = [string, string, string | null, number, number];
type Sample = {id:number,at:number,step:string,status:string,count:number};
export type Analysis = {
  operators:[string,string|null,number,number][], charges:[string,string,number,number|null,number|null][], reports:[number,number,string,string][], costs:[string,string,number,number,number|null][], samples:Sample[], histogram:number[], bounds:number[], responses:number, completed:number,
  rated:number, outputRate:number|null, captures:[string,number][], kernels:Kernel[], kernelLimit:boolean
};

const delay = (n:number) => n < 1000 ? n+" ms" : n/1000+" s";

export function Distribution({analysis:a, total}:{analysis:Analysis,total:number}) {
  return <section className="pr-panel"><h3>Time to first content</h3>
    <p>{total} responses with a first content timestamp at the backend</p>
    <div className="pr-distribution">{a.histogram.map((count,i)=>{
      const label=i===0?"< "+delay(a.bounds[0]):i===a.bounds.length?"≥ "+delay(a.bounds[i-1]):delay(a.bounds[i-1])+" – < "+delay(a.bounds[i]);
      return <div key={label}><span>{label}</span><div className="pr-track"><i style={{width:(100*count/Math.max(1,...a.histogram))+"%"}}/></div><strong>{count}</strong></div>;
    })}</div></section>;
}

export function RequestFlow({row}:{row:{ssh?:number,channel?:number,first?:number,duration?:number}}) {
  const marks:[string,number|undefined][]=[["SSH setup",row.ssh],["Open forwarding channel",row.channel],["Await first content",row.first],["Stream to backend finish",row.duration]];
  let previous=0;
  const stages:{label:string,elapsed:number}[]=[];
  for (const [label,t] of marks) {
    if (t===undefined || t<previous) continue;
    stages.push({label:label==="Await first content" && !stages.length?"Entry to first content":label==="Stream to backend finish" && row.first===undefined?"Remaining time to finish":label,elapsed:t-previous});
    previous=t;
  }
  const max=Math.max(0,...stages.map(s=>s.elapsed));
  return <section className="pr-flow"><h4>Request flow</h4><small>Consecutive intervals on the backend clock. Amber marks the longest observed interval.</small>
    {stages.length?<ol>{stages.map(s=><li key={s.label}><span>{s.label}</span><div className="pr-track"><i className={s.elapsed===max?"longest":""} style={{width:100*s.elapsed/Math.max(1,max)+"%"}}/></div><strong>{delay(s.elapsed)}</strong></li>)}</ol>:<p>Waiting for backend timestamps.</p>}</section>;
}

type Activity={kind:string,name:string,op?:string,us:number,ts:number,stream?:number,grid?:unknown,block?:unknown,dims?:unknown,types?:unknown};

function operation(op:string|null|undefined, kind:string) {
  if(kind==="gpu_memcpy")return "Memory copy";
  if(kind==="gpu_memset")return "Memory initialization";
  if(!op)return "Unattributed kernel";
  if(/moe.*gemm/i.test(op))return "Expert matrix multiplication";
  if(/marlin.*gemm/i.test(op))return "Quantized matrix multiplication";
  if(/^(aten::(mm|matmul|bmm|addmm|linear))$/.test(op))return "Matrix multiplication";
  if(/attention|attn/i.test(op))return "Attention";
  if(/norm/i.test(op))return "Normalization";
  return op.split("::").at(-1)!.replaceAll("_"," ").trim() || op;
}

function RawSample({sample}:{sample:Sample}) {
  const [offset,setOffset]=useState(0);
  const [rows,setRows]=useState<Activity[]|null>(null);
  const [failed,setFailed]=useState(false);
  useEffect(()=>{
    const controller=new AbortController();
    setRows(null);setFailed(false);
    const query=new URLSearchParams({from:String(sample.at-1),to:String(sample.at+1),capture:String(sample.id),offset:String(offset)});
    void fetch("/api/profiling/timeline/?"+query,{signal:controller.signal}).then(async r=>{
      if(!r.ok)throw Error();
      const data=await r.json();if(!Array.isArray(data.rows))throw Error();
      if(!controller.signal.aborted)setRows(data.rows);
    }).catch(()=>{if(!controller.signal.aborted)setFailed(true);});
    return ()=>controller.abort();
  },[sample.id,sample.at,offset]);
  return <div className="pr-events"><h4>Device events for batch {sample.step}</h4>
    <small>{sample.count.toLocaleString()} events · {sample.count?offset+1:0}–{Math.min(offset+100,sample.count)} shown</small>
    <div className="pr-scroll">{failed?<p>Capture unavailable.</p>:!rows?<p>Reading capture…</p>:rows.map((r,i)=><details key={offset+i}>
      <summary>{operation(r.op,r.kind)} <b>{r.us.toFixed(2)} µs</b></summary>
      <dl><dt>CUDA symbol</dt><dd>{r.name}</dd><dt>Framework operator</dt><dd>{r.op??"Unattributed"}</dd>
      <dt>Stream / timestamp</dt><dd>{r.stream??"—"} / {r.ts} µs</dd><dt>Launch grid / block</dt><dd>{JSON.stringify(r.grid)} / {JSON.stringify(r.block)}</dd>
      <dt>Input shapes and types</dt><dd>{JSON.stringify(r.dims)} · {JSON.stringify(r.types)}</dd></dl>
      </details>)}</div><button disabled={!offset} onClick={()=>setOffset(offset-100)}>Previous events</button>{" "}
      <button disabled={offset+100>=sample.count} onClick={()=>setOffset(offset+100)}>Next events</button></div>;
}

export function RequestEvidence({id,start,end}:{id:string,start:number,end:number}){
  const [offset,setOffset]=useState(0),[selected,setSelected]=useState<Sample|null>(null);
  const [page,setPage]=useState<{more:boolean,batches:(Sample&{prefill:number,width:number})[]}|null>(null);
  const [failed,setFailed]=useState(false);
  useEffect(()=>{
    const controller=new AbortController();
    setPage(null);setFailed(false);
    fetch("/api/profiling/timeline/?"+new URLSearchParams({trace:id,from:String(start),to:String(end),offset:String(offset)}),{signal:controller.signal})
      .then(async r=>{if(!r.ok)throw Error();const data=await r.json();if(!controller.signal.aborted)setPage(data);})
      .catch(()=>{if(!controller.signal.aborted)setFailed(true);});
    return ()=>controller.abort();
  },[id,start,end,offset]);
  return <div><h4>Forwards in this request</h4>{failed?<p>Batch details unavailable.</p>:!page?<p>Reading scheduler evidence…</p>:<>
    {page.batches.length===0 && <p>No scheduled forwards in this interval.</p>}
    <div className="pr-forward-list">{page.batches.map((b,i)=><button key={b.step} disabled={!b.count} onClick={()=>setSelected(b)} aria-pressed={selected?.step===b.step}>
      <span>{offset+i+1}. {b.prefill?"Prompt processing":"Token generation"} · {b.width} {b.width===1?"request":"requests"}</span>
      <b>{b.count?b.count.toLocaleString()+" events":b.status??"No capture"}</b></button>)}</div>
    {(offset>0||page.more)&&<><button disabled={!offset} onClick={()=>{setOffset(offset-20);setSelected(null);}}>Earlier forwards</button>{" "}
    <button disabled={!page.more} onClick={()=>{setOffset(offset+20);setSelected(null);}}>Later forwards</button></>}
    </>}
    {selected && <RawSample key={selected.id} sample={selected}/>}</div>;
}

function Counters({report}:{report:Analysis["reports"][number]}) {
  const [id,at,workload,sha]=report;
  const [offset,setOffset]=useState(0);
  const [page,setPage]=useState<{rows:string[][],more:boolean}|null>(null);
  const [error,setError]=useState(false);
  useEffect(()=>{
    const controller=new AbortController();
    setPage(null);setError(false);
    void fetch("/api/profiling/timeline/?from="+(at-1)+"&to="+(at+1)+"&report="+id+"&offset="+offset,{signal:controller.signal})
      .then(async r=>{if(!r.ok)throw Error();const p=await r.json();if(!controller.signal.aborted)setPage(p);})
      .catch(()=>{if(!controller.signal.aborted)setError(true);});
    return ()=>controller.abort();
  },[at,id,offset]);
  return <section><p>{workload} · Nsight Compute CSV · SHA-256 <code>{sha}</code></p>
    {error?<p>Counter report unavailable.</p>:page?<div className="pr-scroll"><table><thead><tr>{["Launch","Kernel","Counter","Unit","Raw value"].map(k=><th key={k}>{k}</th>)}</tr></thead><tbody>
      {page.rows.map((row,i)=><tr key={i}>{row.map((v,j)=><td key={j}>{v}</td>)}</tr>)}</tbody></table></div>:<p>Reading counters…</p>}
    <button disabled={!offset} onClick={()=>setOffset(offset-100)}>Previous 100</button>{" "}
    <button disabled={!page?.more} onClick={()=>setOffset(offset+100)}>Next 100</button></section>;
}

export function DeviceActivity({analysis:a,steps}:{analysis:Analysis,steps:number}) {
  const [counter,setCounter]=useState(0);
  const report=a.reports.find(r=>r[0]===counter);
  const groups=new Map<string,{us:number,calls:number}>();
  for(const [kind,op,calls,us] of a.operators??[]){
    const key=operation(op,kind),g=groups.get(key)??{us:0,calls:0};
    g.us+=us;g.calls+=calls;groups.set(key,g);
  }
  const ranked=[...groups.entries()].sort((a,b)=>b[1].us-a[1].us);
  const total=ranked.reduce((n,[,g])=>n+g.us,0);
  const recorded=a.captures.find(([s])=>s==="recorded")?.[1]??0;
  return <section className="pr-panel"><h2>Where did the GPU spend time?</h2>
    <p><strong>{recorded.toLocaleString()} of {steps.toLocaleString()}</strong> scheduled batches have recorded device activity in this window.</p>
    {ranked.length>0 && <><p>Share of summed device time across recorded launches and transfers. Overlapping events each contribute their duration.</p>
      <div className="pr-oplist">{ranked.slice(0,8).map(([name,g])=><div key={name}><strong>{name}</strong>
      <div className="pr-track"><i style={{width:100*g.us/(total||1)+"%"}}/></div>
      <span>{(100*g.us/(total||1)).toFixed(1)}% · {(g.us/1000).toFixed(2)} ms</span></div>)}</div></>}
    {a.kernels.length>0 && <details className="pr-disclose"><summary>Inspect individual kernels and transfers</summary>
    <p>{a.kernelLimit?"Top 100 groups by summed device time.":"Groups ranked by summed device time."} Expand a row for its exact symbol.</p>
    <div className="pr-scroll">{a.kernels.map(([kind,name,op,n,us])=><details key={JSON.stringify([kind,name,op])}>
      <summary>{operation(op,kind)} · {n.toLocaleString()} calls <b>{(us/1000).toFixed(2)} ms</b></summary>
      <dl><dt>Framework operator</dt><dd>{op??"Unattributed"}</dd><dt>Mean duration</dt><dd>{(us/n).toFixed(2)} µs</dd><dt>CUDA symbol</dt><dd>{name}</dd></dl>
    </details>)}</div></details>}
    <details className="pr-disclose"><summary>Hardware counter evidence · {a.reports.length} reports</summary>
    {a.reports.length?<label>Workload <select value={report?.[0]??0} onChange={e=>setCounter(+e.target.value)}><option value={0}>Select a capture</option>{a.reports.map(([id,at,label])=><option key={id} value={id}>{label} · {new Date(at).toLocaleTimeString()}</option>)}</select></label>:
    <p>Distinguishing memory bandwidth, compute saturation and instruction stalls requires hardware counters. No counter report is linked in this window.</p>}
    {report && <Counters key={report[0]} report={report}/>}</details></section>;
}

export function Economics({analysis,kind}:{analysis:Analysis,kind:"task"|"request"}) {
  const records=analysis.costs.filter(row=>row[0]===kind);
  return <section className="pr-panel"><h3>{kind==="task"?"Business task outcomes":"Cost per request"}</h3>
    {records.length===0?<p>{kind==="task"?"No business outcomes linked for this window. Import completed task records with their actual cost and success status.":"No request charges imported for this window."}</p>:
      <div className="pr-scroll"><table><thead><tr><th>Currency</th><th>{kind==="task"?"Finished tasks":"Charged requests"}</th>{kind==="task"&&<th>Succeeded</th>}<th>Total cost</th><th>Mean cost / {kind}</th>{kind==="task"&&<th>Spend / successful task</th>}</tr></thead><tbody>
      {records.map(([,currency,count,micros,success])=><tr key={currency}><td>{currency}</td><td>{count}</td>{kind==="task"&&<td>{success} ({Math.round(100*(success??0)/count)}%)</td>}<td>{(micros/1e6).toLocaleString(undefined,{maximumFractionDigits:6})}</td><td>{(micros/1e6/count).toLocaleString(undefined,{maximumFractionDigits:6})}</td>{kind==="task"&&<td>{success?(micros/1e6/success).toLocaleString(undefined,{maximumFractionDigits:6}):"—"}</td>}</tr>)}
      </tbody></table></div>}
    {kind==="request" && analysis.charges.length>0 && <><h4>Highest-cost requests per currency</h4>
      <div className="pr-scroll"><table><thead><tr>{["Request","Charge","Input tokens","Output tokens"].map(k=><th key={k}>{k}</th>)}</tr></thead><tbody>
      {analysis.charges.map(([id,currency,micros,input,output])=><tr key={id}><td>{id}</td><td>{currency} {(micros/1e6).toLocaleString(undefined,{maximumFractionDigits:6})}</td><td>{input??"—"}</td><td>{output??"—"}</td></tr>)}
      </tbody></table></div></>}</section>;
}
