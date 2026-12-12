"""Vector chart for the two-page experiment report. Coordinates in PDF points."""
import math
from reportlab.lib.colors import HexColor
INK='#172c3a'; MUTED='#4d626d'; BLUE='#1a6285'; ORANGE='#b54c29'; GREEN='#00715e'
def text(c,x,y,s,size=9,face='Helvetica',color=INK):
    c.setFillColor(HexColor(color)); c.setFont(face,size); c.drawString(x,y,str(s))
def rule(c,x1,y1,x2,y2,color='#c7d4d9',w=.6,dash=None):
    c.setStrokeColor(HexColor(color)); c.setLineWidth(w); c.setDash(dash or []); c.line(x1,y1,x2,y2); c.setDash([])
def chart(c,y,title,points,xmax,ymax,unit='',target=None,mark=None,span=None,baseline=None,bottom=False,h=53,xtick=None,step=False,log_scale=False):
    left,right=80,555
    text(c,40,y+h+7,title,9,'Helvetica-Bold')
    if ymax<=0: ymax=1
    def X(v):return left+(right-left)*min(max(v,0),xmax)/xmax
    if log_scale: ymax=10**math.ceil(math.log10(ymax))
    def Y(v):
        if log_scale: return y+h*(math.log10(min(ymax,max(.1,v)))+1)/(math.log10(ymax)+1)
        return y+h*min(max(v,0),ymax)/ymax
    if span:
        c.setFillColor(HexColor('#ffe5ce')); c.rect(X(span[0]),y,max(1.5,X(span[1])-X(span[0])),h,fill=1,stroke=0)
    ticks=[10**k for k in range(-1,int(math.log10(ymax))+1)] if log_scale else [0,ymax/2,ymax]
    for v in ticks:
        yy=Y(v); rule(c,left,yy,right,yy)
        c.setFillColor(HexColor(MUTED)); c.setFont('Helvetica',7.2); c.drawRightString(left-5,yy-2,f'{v:g}{unit}')
    if target is not None:
        rule(c,left,Y(target),right,Y(target),ORANGE,1.05,[3,2])
    for series,color in [(baseline or [],MUTED),(points,BLUE)]:
        prev=None
        for t,v in series:
            if v is None: prev=None; continue
            xy=X(t),Y(v)
            if prev is not None:
                if step:
                    rule(c,*prev,xy[0],prev[1],color,1.1); rule(c,xy[0],prev[1],*xy,color,1.1)
                else: rule(c,*prev,*xy,color,1.05)
            else: c.setFillColor(HexColor(color)); c.circle(*xy,1.05,fill=1,stroke=0)
            prev=xy
    if mark is not None: rule(c,X(mark),y,X(mark),y+h,ORANGE,1,[2,2])
    if bottom:
        tick=xtick or max(1,round(xmax/5))
        for n in range(0,int(xmax)+1,tick):
            c.setFillColor(HexColor(MUTED)); c.setFont('Helvetica',7); c.drawCentredString(X(n),y-12,str(n))
        text(c,right-91,y-24,'Elapsed time (seconds)',8,color=MUTED)
