"""Create the stress-test report from measured replay and incident files."""
import csv, json, math, sqlite3, statistics, sys
from pathlib import Path
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import letter

root=Path(__file__).resolve().parents[1]
facts=json.loads((root/'report-notes.json').read_text())
screen=json.loads((root/'screen-summary.json').read_text())
matched=json.loads((root/'matched-confirm.json').read_text())
p=json.loads((root/'random-incident.json').read_text())
trials=json.loads((root/'random-manifest.json').read_text())
incident=trials[p['trial']]
rows=list(csv.DictReader((root/'randomized-pairs.csv').open()))
blue='#11608a';orange='#bf592b';green='#00735e';ink='#172d3d';muted='#4d626e';line='#cadae2'
c=Canvas(str(root/'raon-stress-report.pdf'),pagesize=letter)
c.setTitle('Raon serving on one A100')
def text(x,y,s,size=10,bold=False,color=ink):
    c.setFillColor(HexColor(color));c.setFont('Helvetica-Bold' if bold else 'Helvetica',size);c.drawString(x,y,str(s))
def rule(x1,y1,x2,y2,color=line,width=.7,dash=None):
    c.setStrokeColor(HexColor(color));c.setLineWidth(width);c.setDash(dash or []);c.line(x1,y1,x2,y2);c.setDash([])
def para(s,x,y,width,size=10,lead=14):
    for ln in simpleSplit(s,'Helvetica',size,width):
        text(x,y,ln,size);y-=lead
    return y
def head(k,title,subtitle):
    text(38,752,k,9,True,green);text(38,716,title,25,True);para(subtitle,38,690,534,10.5)
def footer(n):
    rule(38,43,574,43);text(38,28,'Raon-1-mini  /  A100-SXM4-40GB  /  '+root.name,8,color=muted);text(553,28,str(n)+'/2',8,color=muted)
def chart(y,title,key,scale,ticks,mark=False):
    x0=82;x1=568;h=66
    def X(s):return x0+(x1-x0)*(s-lo)/(hi-lo)
    def Y(s):return y+h*scale(s)
    text(38,y+h+14,title,11,True)
    for t in ticks:
        rule(x0,Y(t),x1,Y(t));text(39,Y(t)-3,f'{t:g}',8,color=muted)
    if key=='p95':rule(x0,Y(1),x1,Y(1),green,1,[3,2])
    for a,color in [('standard',blue),('randomprof',orange)]:
        prev=None
        for row in rows:
            if key=='users' and a=='randomprof':continue
            z=float(row['standard_start'])
            v=float(row['users'] if key=='users' else row[a+('_p95_lower_bound' if key=='p95' else '_peak_wait')])
            xy=X(z),Y(v)
            if prev:rule(*prev,*xy,color,.67)
            prev=xy
            c.setFillColor(HexColor(color))
            if key=='p95' and int(row[a+'_timeouts'])>0:
                t=c.beginPath();t.moveTo(xy[0],xy[1]+2.5);t.lineTo(xy[0]-2,xy[1]-1.5);t.lineTo(xy[0]+2,xy[1]-1.5);t.close();c.drawPath(t,stroke=0,fill=1)
            else:c.circle(*xy,1.2,fill=1,stroke=0)
    z=next(float(row['standard_start']) for row in rows if row['tag']==incident['tag'])
    rule(X(z),y,X(z),y+h,muted,.7,[2,2])
    if mark:
        for f in (0,.25,.5,.75,1):
            x=x0+f*(x1-x0);text(x-5,y-14,f'{(hi-lo)*f/60:.1f}',8,color=muted)
        text(341,y-28,'Elapsed minutes on the baseline schedule',8,color=muted)

lo=float(rows[0]['standard_start']);hi=float(rows[-1]['standard_start'])
head('RANDOMIZED LOAD TEST','When Raon crosses one second','Client latency runs from burst release to the first non-whitespace text. The provisional target is p95 at or below 1.00 second, with every request completed.')
for x,k,v in [(38,'Matched random bursts',len(rows)),(223,'Requests per arm',f"{screen['standard']['requests']:,}"),(407,'Baseline bursts passing',f"{screen['standard']['passing']} / {len(rows)}")]:
    text(x,629,v,22,True);text(x,612,k,9,color=muted)
chart(488,'Concurrent requests released together','users',lambda n:min(1,n/256),[0,128,256])
chart(372,'p95 first visible content, seconds (log scale)','p95',lambda n:(math.log10(min(100,max(.1,n)))+1)/3,[.1,1,10,100])
chart(256,'Largest waiting queue sampled by vLLM','queue',lambda n:min(1,n/256),[0,128,256],True)
text(38,202,'Plain vLLM',9,True,blue);text(116,202,'Profiler',9,True,orange);text(176,202,'Dashed vertical line marks the selected case.',9,color=muted)
y=para('Both curves use the baseline start time of each matched trial. Triangles mark p95 lower bounds where some streams timed out. The load generator drained the queue between bursts.',38,182,532,9,13)
y=para(facts['screen_text'],38,y-8,532,10,14)
para(facts['deployment_text'],38,y-8,532,9,13);footer(1);c.showPage()
head('INCIDENT AND KERNEL REPLAY','Where the late requests waited',facts['incident_intro'])
y=647
for section,body in facts['incident_sections']:
    text(38,y,section,12,True);y=para(body,38,y-17,534,10,14)-13
# One clean and one marked 2,436-token replay, aligned at client burst release.
arm='edgebase'
tag='cliff-trace-+4-paired'
step_cases=json.loads((root/'cliff-steps.json').read_text())[arm]
clean=step_cases['edge-8-2432-+4-2'];deep=step_cases[tag]
origin=json.loads((root/'results'/arm/tag/'summary.json').read_text())['start']
db=sqlite3.connect('file:'+str(root/'traces'/arm/'profiling.sqlite')+'?mode=ro&immutable=1',uri=True)
segments=[]
for st in deep['steps']:
    rec=db.execute("select payload from event where kind='capture' and step=?",(st['step'],)).fetchone()
    if rec:
        data=json.loads(rec[0]);a,b=data['capture_start']-origin,data['capture_end']-origin
        if a<deep['first_s']:segments.append((a,min(b,deep['first_s'])))
db.close()
assert segments
text(38,y,'The last user at 2,436 tokens',11,True);y-=18
left=130;right=551;xmax=max(2,math.ceil(deep['first_s']))
def clockx(t):return left+(right-left)*t/xmax
for label,obs,dy in [('Clean replay',clean,0),('Marked replay',deep,-17)]:
    yy=y+dy;text(38,yy-3,label,8,color=muted);rule(left,yy,right,yy)
    rule(left,yy,clockx(obs['first_s']),yy,blue,2)
    if dy:
        for a,b in segments:rule(clockx(a),yy,clockx(b),yy,orange,5)
    c.setFillColor(HexColor(blue));c.circle(clockx(obs['first_s']),yy,2.5,stroke=0,fill=1)
for t in range(xmax+1):
    xx=clockx(t);text(xx-2,y-31,str(t)+'s',7,color=muted)
y=para(f"Orange shows diagnostic capture before visible text. Capture began {segments[0][0]:.2f} s after release. Blue dots mark the last user's first visible content.",38,y-46,532,8,11)-10
text(38,y,'Matched confirmation bursts',12,True);y-=21
for x,l in [(38,'Serving image'),(244,'Requests'),(321,'P95, s'),(401,'Passing bursts'),(500,'Block p95, s')]:text(x,y,l,8,True,muted)
y-=7;rule(38,y,574,y)
for name,label in facts['display_arms'].items():
    a=matched['arms'][name];y-=17
    for x,v in [(38,label),(244,str(a['pooled']['n'])),(321,f"{a['pooled']['p95']:.3f}"),(401,f"{a['passing_bursts']} / 20"),(500,' / '.join(f"{b['p95']:.2f}" for b in a['blocks']))]:text(x,y,v,9)
y-=26
for section,body in facts['closing_sections']:
    text(38,y,section,11,True);y=para(body,38,y-16,534,9,12)-10
assert y>40, f'page two overflows at {y}'
footer(2);c.showPage();c.save()
