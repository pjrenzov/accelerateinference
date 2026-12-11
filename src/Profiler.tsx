import {useEffect, useId, useRef, useState} from "react";
import "./macro-profiler.css";

type Metric="tasks"|"spend"|"unitCost"|"first"|"speed"|"work";
type Summary=Record<Metric,number|null>&{taskCount:number,charges:number,costTasks:number,p95:number|null,timed:number,p10:number|null,rated:number,tokens:number};
type Point={at:number,arrivals:number,completed:number,flow:number,tokens:number,running:number|null,waiting:number|null,kv:number|null,p95:number|null}&Record<Exclude<Metric,"work">,number|null>;
type Breakdown=[string,Summary];
type Detail={summary:Summary,series:Point[],ops:[string,number][],steps:number,covered:number,prefill:number,decode:number,width:number|null,gpu:number|null,queue:number|null,gaps:number|null,preemptions:number,cache:[string,number,number][],attention:[string,number,number][]};
type Frame={start:number,end:number,currency:string,currencies:string[],current:Detail,previous:Summary,workloads:Breakdown[],bands:Breakdown[]};
const metrics:Metric[]=["tasks","spend","unitCost","first","speed","work"];
const names:Record<Metric,string>={tasks:"Successful business tasks",spend:"Total inference spend",unitCost:"Cost per successful task",first:"Time until an answer starts",speed:"Answer delivery speed",work:"Work served"};
const sources:Record<Metric,string>={tasks:"Business outcomes",spend:"Request billing",unitCost:"Task costs and outcomes",first:"Backend first-content timestamps",speed:"Engine stream token timestamps",work:"Engine completions"};
const num=(n:number,d=1)=>n.toLocaleString(undefined,{maximumFractionDigits:d});
const time=(n:number)=>n>=1000?num(n/1000,2)+" s":num(n,1)+" ms";
const clock=(n:number)=>new Date(n).toLocaleTimeString([],{hour:"2-digit",minute:"2-digit"});
function value(m:Metric,v:number|null,cur:string){
  if(v===null)return "—";
  if(m==="unitCost"||m==="spend")return cur+" "+num(v,6);
  if(m==="first")return time(v);
  if(m==="speed")return num(v)+" tok/s";
  return num(v,0);
}
function note(m:Metric,s:Summary){
  switch(m){
    case "tasks":return s.taskCount?num(100*(s.tasks??0)/s.taskCount)+"% of "+num(s.taskCount)+" finished tasks succeeded":"No task outcomes in window";
    case "spend":return s.charges?num(s.charges)+" charged requests":"No request charges in window";
    case "unitCost":return s.costTasks?num(s.costTasks)+" costed tasks in this currency":"No costed tasks in window";
    case "first":return s.p95===null?"No backend timings in window":"p95 "+time(s.p95)+" · "+num(s.timed)+" responses";
    case "speed":return s.p10===null?"No eligible multi-chunk streams":"p10 "+num(s.p10)+" tok/s · "+num(s.rated)+" streams";
    case "work":return num(s.tokens)+" output tokens · completed requests";
  }
}
function change(m:Metric,s:Summary,p:Summary){
  const a=s[m],b=p[m];
  if(a===null||b===null)return "No comparison";
  if(!b)return a===0?"No change":"Previous window was zero";
  const pct=100*(a-b)/b;
  return (pct>0?"+":"")+num(pct)+"% vs prior window";
}
const seriesKey=(m:Metric):keyof Point=>m==="work"?"completed":m;

function Plot({values,labels,title,unit="",color="#95e6c7",compact=false,comparison}:{comparison?:{name:string,values:(number|null)[]},values:(number|null)[],labels?:string[],title:string,unit?:string,color?:string,compact?:boolean}){
  const id=useId();
  const measured=[...values,...(comparison?.values??[])].filter((v):v is number=>v!==null);
  if(!measured.length)return <div className={compact?"mp-nospark":"mp-empty"}>{!compact&&"No observations in this selection."}</div>;
  const max=Math.max(...measured,0),scale=max||1,w=440,h=compact?48:128;
  const x=(i:number)=>8+(w-16)*i/Math.max(1,values.length-1),y=(v:number)=>h-6-(h-14)*v/scale;
  function line(points:(number|null)[]){
    let path="",connected=false;
    points.forEach((v,i)=>{if(v===null){connected=false;return;}path+=(connected?" L":" M")+x(i)+" "+y(v);connected=true;});
    return path;
  }
  return <figure className={"mp-plot"+(compact?" mini":"")}><svg role="img" aria-labelledby={id} viewBox={`0 0 ${w} ${h}`} preserveAspectRatio="none">
    <title id={id}>{title}{unit?" · "+unit:""}</title>
    {[0,.5,1].map(f=><line key={f} x1="0" x2={w} y1={y(f*scale)} y2={y(f*scale)} stroke="#31423e" strokeDasharray="3 5"/>)}
    <path d={line(values)} fill="none" stroke={color} strokeWidth={compact?2:2.6} vectorEffect="non-scaling-stroke"/>
    {comparison&&<><path d={line(comparison.values)} fill="none" stroke="#edb88f" strokeWidth="2" strokeDasharray="4 3" vectorEffect="non-scaling-stroke"/>{comparison.values.map((v,i)=>v===null?null:<circle key={i} cx={x(i)} cy={y(v)} r="3" fill="#edb88f"><title>{comparison.name} · {labels?.[i]} · {num(v,3)} {unit}</title></circle>)}</>}
    {values.map((v,i)=>v===null?null:<circle key={i} cx={x(i)} cy={y(v)} r={compact?1.7:3.2} fill={color}><title>{labels?.[i]??i+1} · {num(v,3)} {unit}</title></circle>)}</svg>
    {!compact&&<figcaption><span>{labels?.[0]}</span><span>0 – {num(max,3)} {unit}</span><span>{labels?.at(-1)}</span></figcaption>}{comparison&&<small className="mp-legend">● Median <b>● {comparison.name}</b></small>}</figure>;
}
function Share({items,title,unit}:{items:[string,number][],title:string,unit:string}){
  const colors=["#85d7b1","#c5aff0","#eaa67f","#78bad4","#e4cd84","#7a9390","#8991b8"];
  const total=items.reduce((s,[,v])=>s+v,0);let at=0;
  const stops=items.map(([,v],i)=>{const from=at;at+=100*v/(total||1);return colors[i%colors.length]+" "+from+"% "+at+"%";});
  return <section className="mp-box"><h3>{title}</h3>{total?<div className="mp-share"><div className="mp-ring" style={{background:"conic-gradient("+stops.join(",")+")"}} aria-hidden="true"><i/></div><ul>{items.map(([k,v],i)=><li key={k}><i style={{background:colors[i%colors.length]}}/>{k}<b>{num(100*v/total)}% · {num(v)} {unit}</b></li>)}</ul></div>:<p>No observations in this selection.</p>}</section>;
}
function WorkloadRows({rows,m,cur,onClick,dimension}:{rows:Breakdown[],m:Metric,cur:string,onClick:(s:string)=>void,dimension:string}){
  return <div className="mp-rows"><div className="mp-rowhead"><span>{dimension}</span><span>{names[m]}</span></div>{rows.map(([label,s])=><button key={label} onClick={()=>onClick(label)}>
    <strong>{label}</strong><span>{value(m,s[m],cur)} <i>→</i></span><small>{note(m,s)}</small></button>)}</div>;
}
const dimensionName=(axis:string)=>axis==="prompt"?"Prompt length":"Peak concurrency";
function Capacity({d,m}:{d:Detail,m:Metric}){
  const labels=d.series.map(p=>clock(p.at));
  return <><div className="mp-ministats">{[["Scheduled batches",num(d.steps)],["Median batch width",d.width===null?"—":num(d.width)],["Queue wait · p95",d.queue===null?"—":time(d.queue)],["GPU forward · median",d.gpu===null?"—":time(d.gpu)]].map(([k,v])=><div key={k}><small>{k}</small><strong>{v}</strong></div>)}</div>
    {(m==="tasks"||m==="spend"||m==="unitCost")&&<p className="mp-caption">Serving measurements cover traced traffic for this selection. Business attribution requires linked workload and task records.</p>}
    <div className="mp-twocol">{([["Running requests","running","requests"],["Waiting requests","waiting","requests"],["Output throughput","flow","tok/s"],["KV-cache occupancy","kv","%"]] as const).map(([title,key,unit])=><section className="mp-box" key={key}><h3>{title}</h3><Plot title={title} values={d.series.map(p=>p[key]===null?null:p[key]!*(key==="kv"?100:1))} labels={labels} unit={unit}/></section>)}</div>
    <p className="mp-caption">Running, waiting and KV occupancy show the scheduler peak per interval. Output tokens are credited when a request finishes. Shared batch gauges describe the entire batch.</p>
    <div className="mp-twocol"><Share title="Scheduled token mix" unit="tokens" items={[["Prompt",d.prefill],["Decode",d.decode]]}/><Share title="Recorded GPU operation time" unit="ms" items={d.ops}/></div>
    <p className="mp-caption">{num(d.covered)} of {num(d.steps)} batches have recorded device activity. Operation time sums overlapping launches.</p>
    <div className="mp-twocol"><section className="mp-box"><h3>Prefix-cache reuse by prompt length</h3>{d.cache.length?<><Plot title="Prefix-cache hit rate" values={d.cache.map(([,h,n])=>n?100*h/n:null)} labels={d.cache.map(([k])=>k)} unit="%"/>{d.cache.map(([k,h,n])=><p key={k}>{k} · {n?num(100*h/n)+"%":"—"} <small>({num(h)} / {num(n)} lookup tokens)</small></p>)}</>:<p>No eligible cache lookups recorded.</p>}</section>
    <section className="mp-box"><h3>Attention time by context length</h3>{d.attention.length?<><Plot title="Median attention duration" values={d.attention.map(([,v])=>v)} labels={d.attention.map(([k])=>k)} unit="ms"/>{d.attention.map(([k,v,n])=><p key={k}>{k} · {time(v)} <small>median, {n} forwards</small></p>)}</>:<p>No single-request forwards with measured context and attributed attention time.</p>}</section></div>
    <p className="mp-caption">{d.preemptions} preemptions · p95 observed content-chunk gap {d.gaps===null?"unavailable":time(d.gaps)}. Device-wide idle requires device-wide activity telemetry.</p></>;
}
type Route={metric:Metric|null,work:string|null,group:string|null,axis:string,span:number,end:number|null,currency:string};
function readRoute():Route{
  const q=new URLSearchParams(location.search),m=q.get("metric") as Metric;
  const span=Number(q.get("window")),end=Number(q.get("to"));
  return {metric:metrics.includes(m)?m:null,work:q.get("work"),group:q.get("group"),axis:q.get("axis")==="concurrency"?"concurrency":"prompt",span:[300000,3600000,86400000].includes(span)?span:86400000,end:Number.isSafeInteger(end)&&end>86400000?end:null,currency:q.get("currency")??""};
}
export default function Profiler(){
  const snapshots=useRef(new Map<string,Frame>());
  const [route,setRoute]=useState<Route>(readRoute);
  const [result,setResult]=useState<{key:string,data:Frame}|null>(null),[error,setError]=useState(false),[tick,setTick]=useState(0);
  const {metric:m,work,group,axis,span,end,currency}=route;
  const level=!m?1:work===null?2:group===null?3:4;
  const key=JSON.stringify([span,end,work,group,axis,currency]);
  const frame=result?.key===key?result.data:snapshots.current.get(key)??null;
  function move(partial:Partial<Route>,replace=false){
    const next={...route,...partial};const q=new URLSearchParams({window:String(next.span)});
    if(next.end)q.set("to",String(next.end));if(next.metric)q.set("metric",next.metric);
    if(next.work!==null)q.set("work",next.work);if(next.group!==null)q.set("group",next.group);if(next.axis==="concurrency")q.set("axis",next.axis);if(next.currency)q.set("currency",next.currency);
    history[replace?"replaceState":"pushState"](null,"","?"+q.toString());setRoute(next);window.scrollTo({top:0,behavior:"instant"});
  }
  useEffect(()=>{const pop=()=>setRoute(readRoute());window.addEventListener("popstate",pop);return()=>window.removeEventListener("popstate",pop);},[]);
  useEffect(()=>{
    const controller=new AbortController();let timer:ReturnType<typeof setTimeout>;setError(false);
    if(end&&snapshots.current.has(key))return;
    async function load(){
      const to=end??Date.now(),q=new URLSearchParams({from:String(to-span),to:String(to),work:work??"",group:group??"",axis,currency});
      try{const r=await fetch("/api/profiling/metrics/?"+q,{signal:controller.signal});if(!r.ok)throw Error();
        const data:Frame=await r.json();if(!controller.signal.aborted){
          const frozen=JSON.stringify([span,data.end,work,group,axis,currency]);
          snapshots.current.set(frozen,data);
          if(snapshots.current.size>24)snapshots.current.delete(snapshots.current.keys().next().value!);
          setResult({key,data});setError(false);
        }
      }catch{if(!controller.signal.aborted)setError(true);}
      if(!end&&!controller.signal.aborted)timer=setTimeout(load,30000);
    }void load();return()=>{controller.abort();clearTimeout(timer);};
  },[key,tick,end,span,work,axis,group,currency]);
  const detail=frame?.current,s=detail?.summary,cur=frame?.currency??"";
  const selectMetric=(metric:Metric)=>move({metric,work:null,group:null,end:frame?.end??end,axis:metric==="speed"||metric==="work"?"concurrency":"prompt"});
  const overview=()=>move({metric:null,work:null,group:null});
  const label=level===1?"Inference overview":level===2?"Workload breakdown":level===3?"Application behavior":"Serving capacity";
  return <section className="macro-profile"><header className="mp-header"><div><div className="mp-eyebrow">RAON <span>/</span> PROFILING</div><h1>{label}</h1></div>
    <div className="mp-controls"><select aria-label="Time window" value={span} onChange={e=>move({span:+e.target.value})}><option value={300000}>Last 5 minutes</option><option value={3600000}>Last hour</option><option value={86400000}>Last 24 hours</option></select>
    <button onClick={()=>move({end:end?null:(frame?.end??Date.now())})}>{end?"Resume live":"● Live · pause"}</button>
    {(frame?.currencies.length??0)>1&&<select aria-label="Currency" value={cur} onChange={e=>move({currency:e.target.value})}>{frame?.currencies.map(c=><option key={c}>{c}</option>)}</select>}</div></header>
    <div className="mp-context"><nav aria-label="Drilldown path"><button onClick={overview}>Overview</button>{m&&<> / <button onClick={()=>move({work:null,group:null})}>{names[m]}</button></>}
    {work!==null&&<> / <button onClick={()=>move({group:null})}>{work||"All workloads"}</button></>}{group!==null&&<> / {dimensionName(axis)} · {group||"All bands"}</>}</nav>
    <small>{frame?new Date(frame.start).toLocaleDateString()+" "+clock(frame.start)+" – "+new Date(frame.end).toLocaleDateString()+" "+clock(frame.end):"Reading measurements…"}</small></div>
    {error&&<p role="alert">Metrics temporarily unavailable. <button onClick={()=>setTick(t=>t+1)}>Retry</button></p>}
    {!frame||!detail||!s?<p aria-live="polite">{error?"Waiting for measurements.":"Loading aggregate measurements…"}</p>:level===1?<><section className="mp-cards">{[...metrics].sort((a,b)=>Number(s[a]===null)-Number(s[b]===null)).map(metric=><button key={metric} className={"mp-card"+(s[metric]===null?" no-source":"")} onClick={()=>selectMetric(metric)}>
      <div className="mp-cardhead"><h2>{names[metric]}</h2><span aria-hidden="true">↗</span></div><strong className="mp-value">{value(metric,s[metric],cur)}</strong><small>{note(metric,s)}</small>
      <Plot compact title={names[metric]} values={detail.series.map(p=>s[metric]===null?null:p[seriesKey(metric)])}/><footer>{change(metric,s,frame.previous)}</footer></button>)}</section>
      <div className="mp-twocol"><section className="mp-box"><h3>Completed requests over time</h3><Plot title="Completed requests" values={detail.series.map(p=>p.completed)} labels={detail.series.map(p=>clock(p.at))} unit="requests"/></section><section className="mp-box"><h3>Fleet output throughput</h3><Plot title="Output tokens credited at completion" values={detail.series.map(p=>p.flow)} labels={detail.series.map(p=>clock(p.at))} unit="tok/s" color="#edb88f"/></section></div>
    </>:m&&<><section className="mp-focus"><div><div className="mp-eyebrow">{sources[m]}</div><h2>{names[m]}</h2></div><div><strong>{value(m,s[m],cur)}</strong><small>{note(m,s)}</small></div></section>
    {level===2&&<><section className="mp-box"><h3>{names[m]} over time</h3><Plot title={names[m]} labels={detail.series.map(p=>clock(p.at))} values={detail.series.map(p=>s[m]===null?null:p[seriesKey(m)])} unit={m==="first"?"ms":m==="speed"?"tok/s":m==="spend"||m==="unitCost"?cur:""}/></section>
    <h2>Compare workloads</h2><WorkloadRows rows={frame.workloads} m={m} cur={cur} dimension="Workload" onClick={w=>move({work:w,group:null})}/><button className="mp-action" onClick={()=>move({work:"",group:null})}>Explore all workloads →</button>
    {(m==="spend"||m==="work"||m==="tasks")&&<Share title={"Share of "+names[m].toLowerCase()+" by workload"} items={frame.workloads.flatMap(([w,v])=>v[m]===null?[]:[[w,v[m]!] as [string,number]])} unit={m==="spend"?cur:m==="tasks"?"tasks":"requests"}/>}</>}
    {level===3&&<><div className="mp-rowhead"><h2>{names[m]} by {dimensionName(axis).toLowerCase()}</h2><select aria-label="Breakdown dimension" value={axis} onChange={e=>move({axis:e.target.value,group:null})}><option value="prompt">Prompt length</option><option value="concurrency">Peak concurrency</option></select></div>
    <section className="mp-box"><Plot title={names[m]+" by "+dimensionName(axis)} comparison={m==="speed"?{name:"p10",values:frame.bands.map(([,s])=>s.p10)}:m==="first"?{name:"p95",values:frame.bands.map(([,s])=>s.p95)}:undefined} values={frame.bands.map(([,s])=>s[m])} labels={frame.bands.map(([k])=>k)} unit={m==="speed"?"tok/s":m==="first"?"ms":m==="spend"||m==="unitCost"?cur:""}/>
    <p className="mp-caption">{axis==="prompt"?"Prompt lengths use input tokens.":"Concurrency uses peak running requests observed in participating batches within the window."} Unknown includes records without a matching measurement.</p></section>
    {m==="tasks"&&s.taskCount>0&&<Share title="Business task outcomes" unit="tasks" items={[["Succeeded",s.tasks??0],["Unsuccessful",s.taskCount-(s.tasks??0)]]}/>}
    {(m==="spend"||m==="unitCost")&&<div className="mp-ministats"><div><small>Mean charge per billed request</small><strong>{value("spend",s.spend!==null&&s.charges?s.spend/s.charges:null,cur)}</strong></div><div><small>Costed tasks in currency</small><strong>{num(s.costTasks)}</strong></div><div><small>Completed output tokens</small><strong>{num(s.tokens)}</strong></div></div>}
    {m==="work"&&<section className="mp-box"><h3>Request arrivals over time</h3><Plot title="Arriving requests" labels={detail.series.map(p=>clock(p.at))} values={detail.series.map(p=>p.arrivals)} unit="requests"/><small>Arrivals per interval · {num(detail.series.reduce((n,p)=>n+p.arrivals,0))} enqueued, {num(s.work??0)} completed in this window.</small></section>}
    <WorkloadRows rows={frame.bands} m={m} cur={cur} dimension={dimensionName(axis)} onClick={g=>move({group:g})}/><button className="mp-action" onClick={()=>move({group:""})}>Inspect capacity across all bands →</button></>}
    {level===4&&<Capacity d={detail} m={m}/>}</>}
  </section>;
}
