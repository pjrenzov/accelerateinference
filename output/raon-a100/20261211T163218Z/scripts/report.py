from pathlib import Path
import collections,csv,json,math,statistics
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from figures import chart,text,rule,INK,BLUE,MUTED,ORANGE,GREEN
from analyze import j,jl,met,q,ttf
R=Path(__file__).resolve().parent.parent
def load_s(img):return sorted([j(f) for f in (R/'results'/img).glob('*/summary.json')],key=lambda x:x['start'])
def boundary(img):return j(R/'results'/img/'boundary.json')
def short(s):return s['stage'].startswith('short-')
def fmt(v,n=2):return 'n/a' if v is None else f'{v:.{n}f}'
def paragraph(c,y,body,width=510,size=9,leading=12):
    for line in simpleSplit(body,'Helvetica',size,width):
        text(c,40,y,line,size); y-=leading
    return y
def heading(c,y,k,s):
    text(c,40,y,k,9,'Helvetica-Bold',BLUE); text(c,40,y-29,s,23,'Helvetica-Bold')
def footer(c,i):
    rule(c,40,41,555,41)
    text(c,40,27,'Raon-1-mini NVFP4   /   vLLM 7dcdc8a   /   profiler 3b9abb6   /   A100-SXM4 40 GB',8,color=MUTED)
    text(c,528,27,f'{i} / 2',8,color=MUTED)
def table(c,y,headers,body,widths,size=8):
    xs=[40]
    for w in widths:xs.append(xs[-1]+w)
    for i,v in enumerate(headers):text(c,xs[i]+3,y,v,size,'Helvetica-Bold')
    rule(c,40,y-5,xs[-1],y-5)
    for row in body:
        y-=16
        for i,v in enumerate(row):text(c,xs[i]+3,y,v,size)
        rule(c,40,y-5,xs[-1],y-5,'#dce4e8',.4)
    return y-18
def nice(v):
    if v<=0:return 1
    scale=10**math.floor(math.log10(v))
    return next(x*scale for x in [1,2,3,4,5,6,8,10] if x*scale>=v)
def main():
    facts=j(R/'report-facts.json')
    path=R/'raon-a100-report.pdf'; c=Canvas(str(path),pagesize=A4)
    c.setTitle('Raon A100 serving capacity and recovery')
    runs={im:load_s(im) for im in ('baseline','profile')}; traces=j(R/'trace-summary.json')
    records=list(csv.DictReader((R/'results.csv').open()))
    measured=[s for s in runs['profile'] if short(s)]
    t0=measured[0]['start']; tend=measured[-1]['end']-t0
    series=[[],[],[]]; breach=None
    for s in measured:
        st=s['start']-t0; en=s['end']-t0
        series[0].extend([(st,s['rate']),(st+s['offer_window'],0),(en,0)])
        series[1].extend([(st,s['tt95']),(en,s['tt95']),(en,None)])
        _,trend=met(R/'results/profile'/s['stage']/'metrics.jsonl.gz')
        series[2].extend((t['ts']-t0,t.get('vllm:num_requests_waiting')) for t in trend if st<=t['ts']-t0<=en)
        series[2].append((en,None))
        reps=[x for x in measured if x['rate']==s['rate']]
        if breach is None and len(reps)>=2 and all(x['tt95'] and x['tt95']>1 for x in reps): breach=sorted(reps,key=lambda x:x['end'])[1]['end']-t0
    burst_span=None
    for s in runs['profile']:
        if s['stage'] not in ('burst-clean','burst-trace'):continue
        folder=R/'results/profile'/s['stage']; rows=sorted(jl(folder/'requests.jsonl'),key=lambda r:r['i'])
        for phase in ['before','overload','return']:
            first=next(r for r in rows if r['phase']==phase)
            series[0].append((first['scheduled']-t0,first['rate']))
        end=s['end']-t0; series[0].append((end,0)); tend=max(tend,end)
        for n in range(0,len(rows),8):
            group=rows[n:n+8]
            tail=q((ttf(r) for r in group if r['status']=='ok'),95)
            x1=group[0]['scheduled']-t0
            x2=rows[n+8]['scheduled']-t0 if n+8<len(rows) else end
            series[1].extend([(x1,tail),(x2,tail),(x2,None)])
        _,tr=met(folder/'metrics.jsonl.gz')
        series[2].extend((v['ts']-t0,v.get('vllm:num_requests_waiting')) for v in tr if s['start']<=v['ts']<=s['end'])
        series[2].append((end,None))
        if s['stage']=='burst-trace':burst_span=(s['start']-t0,end)
    heading(c,800,'SERVING CAPACITY   /   11 DEC 2026 UTC','Where first-token latency crosses one second')
    y=paragraph(c,748,facts['intro'])
    text(c,40,700,'Profiler ramp and bursts',12,'Helvetica-Bold')
    text(c,40,685,'p95 covers 48 arrivals per short stage and 8 per burst group. The vertical line confirms the first repeat breach. Shading marks page 2.',8,color=MUTED)
    for i,(title,y,arr) in enumerate(zip(['Offered requests per second','Client p95 to first visible content (seconds, log scale)','Requests waiting at vLLM'],[601,505,409],series)):
        chart(c,y,title,arr,tend,nice(max([v for t,v in arr if v is not None]+([1.1] if i==1 else [0]))),target=1 if i==1 else None,mark=breach,span=burst_span,bottom=i==2,step=i!=1,log_scale=i==1,h=58,xtick=max(1,round(tend/500)*100))
    text(c,40,356,'Matched short-turn stages',12,'Helvetica-Bold')
    y=table(c,335,['Image','Offered /s','n','p95, r1 / r2 (s)','Completed /s*','Error rate'],facts['table'],[84,82,48,130,105,64],8.4)
    y=paragraph(c,y,'*Completed rate includes the queue drain. Both repeats use 48 arrivals with the same prompts, timing and output limits across images.',size=8.2,leading=10.5)-7
    for line in facts['p1']:y=paragraph(c,y,line)-7
    footer(c,1); c.showPage()
    heading(c,800,'OVERLOAD AND RECOVERY   /   SINGLE GPU','What happened while requests waited')
    paragraph(c,749,facts['incident'])
    s=next(s for s in runs['profile'] if s['stage']=='burst-trace'); folder=R/'results/profile/burst-trace'; raw=sorted(jl(folder/'requests.jsonl'),key=lambda r:r['i'])
    inc=traces['profile/burst-trace']; t0=s['start']; tail=s['end']-t0
    cap=[(x['start']-t0,x['end']-t0) for x in inc['captures'] if x.get('start') is not None]
    span=(min(x[0] for x in cap),max(x[1] for x in cap)) if cap else None
    shift=next(r['scheduled']-t0 for r in raw if r['phase']=='return')
    _,tr=met(folder/'metrics.jsonl.gz'); queue=[(r['ts']-t0,r.get('vllm:num_requests_waiting')) for r in tr]
    first=[(r['sent']-t0,ttf(r)) for r in raw if r['status']=='ok']; first.sort()
    chart(c,625,'First visible content per successful request (seconds)',first,tail,nice(max([v for _,v in first]+[1.1])),target=1,mark=shift,span=span,h=60)
    chart(c,526,'Waiting requests during the same burst',queue,tail,nice(max([v for _,v in queue if v is not None]+[0])),mark=shift,span=span,bottom=True,h=60)
    text(c,40,483,'The orange band marks GPU capture. Dashed lines mark the one-second target and the return to the starting arrival rate.',8.4,color=MUTED)
    y=456
    for title,paras in facts['p2']:
        text(c,40,y,title,12,'Helvetica-Bold'); y-=17
        for p in paras:y=paragraph(c,y,p,size=9.15,leading=12.25)-5
        y-=8
    if y<44:raise RuntimeError(f'Page two content exceeds safe region: {y}')
    footer(c,2); c.save()
if __name__=='__main__':main()
