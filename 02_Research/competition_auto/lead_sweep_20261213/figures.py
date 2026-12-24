"""Vector artwork from checked tables. ReportLab 4.x. Draw.io source for architecture."""
from pathlib import Path
import csv,xml.etree.ElementTree as ET
from reportlab.graphics.shapes import Drawing,Rect,Line,String,PolyLine,Polygon,Circle
from reportlab.graphics import renderPDF,renderSVG
from reportlab.lib.colors import HexColor
D=Path(__file__).resolve().parent
def data(f):
    with (D/'results'/(f+'.csv')).open() as stream:return list(csv.DictReader(stream))
dark='#143943';green='#006B61';amber='#A44713';muted='#425E69';grid='#D9E5E5';light='#E7F4F0';ink='#132D38';white='#FFFFFF';peach='#FFF1E6'
def col(s):return HexColor(s)
class Fig:
    def __init__(self,w,h):self.w=w;self.h=h;self.g=Drawing(w,h)
    def txt(self,x,y,t,sz=11,b=False,c=ink,align='start'):
        self.g.add(String(x,self.h-y,t,fontName='Helvetica-Bold' if b else 'Helvetica',fontSize=sz,fillColor=col(c),textAnchor=align))
    def box(self,x,y,w,h,c,stroke=None):
        self.g.add(Rect(x,self.h-y-h,w,h,fillColor=col(c),strokeWidth=1,strokeColor=col(stroke) if stroke else None))
    def line(self,x,y,x1,y1,c=grid,lw=.7,dash=None):
        self.g.add(Line(x,self.h-y,x1,self.h-y1,strokeColor=col(c),strokeWidth=lw,strokeDashArray=dash))
    def dot(self,x,y,c,r=3):
        self.g.add(Circle(x,self.h-y,r,fillColor=col(c),strokeColor=col(white),strokeWidth=.9))
    def end(self,name):
        path=str(D/'figures'/name)
        renderPDF.drawToFile(self.g,path+'.pdf')
        renderSVG.drawToFile(self.g,path+'.svg')
        return self.g
def latency():
    m=data('thresholds');assert len(m)==256
    a=Fig(550,258)
    X=lambda t:49+(t-235)*480/70
    Y=lambda n:218-173*n/160
    a.txt(12,16,'Cases (n = 256)',11,True,dark)
    for x,c,lab in [(138,amber,'Table absent at sample'),(342,green,'Late after buffering')]:
        a.line(x,12,x+22,12,c,2.5,[4,2] if c==amber else None);a.txt(x+28,16,lab,11,True,c)
    for n in (0,40,80,120,160):
        a.line(X(235),Y(n),X(305),Y(n));a.txt(40,Y(n)+3,str(n),10,False,muted,'end')
    for u in (240,250,260,270,280,290,300):
        a.line(X(u),Y(0),X(u),Y(0)+3,muted)
        a.txt(X(u),234,str(u),10,u in (250,280,300),dark,'middle')
    a.txt(289,252,'Preparation lead L (ms)',11,True,dark,'middle')
    for u in [250,280,300]:a.line(X(u),Y(0),X(u),Y(160),grid,.9,[3,3])
    for key,c in [('min_staged_lead_ms',amber),('min_buffered_lead_ms',green)]:
        v=sorted(float(r[key]) for r in m);n=sum(t>235 for t in v)
        pts=[X(235),a.h-Y(n)]
        for t in v:
            if t<=235 or t>305:continue
            pts.extend([X(t),a.h-Y(n),X(t),a.h-Y(n-1)]);n-=1
        pts.extend([X(305),a.h-Y(n)])
        a.g.add(PolyLine(pts,strokeColor=col(c),strokeWidth=2.1,strokeDashArray=[5,2.5] if c==amber else None))
        for u in [250,280,300]:
            y=sum(t>u for t in v)
            if y or c==green:a.dot(X(u),Y(y),c,3.4)
    a.txt(X(250)+4,53,'138',11,True,amber)
    a.txt(X(250)-5,94,'134',11,True,green,'end')
    a.txt(X(280)+9,Y(46)-2,'46',11,True,amber)
    a.txt(X(280)-2,207,'0',11,True,green,'middle')
    a.txt(X(300),207,'0',11,True,green,'middle')
    return a.end('Lead_time')
def agreement():
    m=data('cutoffs')[::-1]
    a=Fig(550,235);X=lambda u:53+u*.93;Y=lambda n:191-151*n/8
    a.txt(13,16,'Plans differing from the full-window reference (%)',11,True,dark)
    for n in range(0,9,2):
        a.line(X(0),Y(n),X(500),Y(n));a.txt(42,Y(n)+4,str(n),10,False,muted,'end')
    for u in [0,100,200,300,400,500]:
        a.txt(X(u),207,str(u),10,False,muted,'middle')
    for r in m:
        l=int(r['early_ms']);n=float(r['different_pct']);c=green if l==10 else amber if l==300 else dark
        x=X(l);a.line(x,Y(0),x,Y(n),c,1.7);a.dot(x,Y(n),c,3.4)
        if l in [10,100,300,500]:
            a.txt(x+(6 if l==10 else 0),Y(n)-(20 if l==10 else 10),f'{n:.2f}%',11,True,c,'start' if l==10 else 'middle')
    a.txt(283,226,'Observation cutoff before T (ms)',11,True,dark,'middle')
    return a.end('Plan_agreement')
def arch():
    a=Fig(670,244)
    mx=ET.Element('mxfile',host='app.diagrams.net')
    sheet=ET.SubElement(mx,'diagram',id='ta-schedule',name='Buffered selection')
    model=ET.SubElement(sheet,'mxGraphModel',page='1',pageWidth='670',pageHeight='244',grid='1',gridSize='5')
    root=ET.SubElement(model,'root')
    ET.SubElement(root,'mxCell',id='0');ET.SubElement(root,'mxCell',id='1',parent='0')
    def node(i,x,y,w,h,rows,bg,bd):
        a.box(x,y,w,h,bg,bd)
        label=''
        for j,t in enumerate(rows):
            a.txt(x+w/2,y+h/2+(j-(len(rows)-1)/2)*17+4,t,12 if j==0 else 11,j==0,bd if j==0 else ink,'middle')
            label+=('<b>'+t+'</b>' if j==0 else '<br>'+t)
        z=ET.SubElement(root,'mxCell',id=i,value=label,vertex='1',parent='1',style=f'html=1;whiteSpace=wrap;fillColor={bg};strokeColor={bd};fontColor={ink};fontSize=12;spacing=3;')
        ET.SubElement(z,'mxGeometry',**{'as':'geometry','x':str(x),'y':str(y),'width':str(w),'height':str(h)})
    def note(i,x,y,t,clr,w):
        a.txt(x,y,t,11,True,clr)
        z=ET.SubElement(root,'mxCell',id=i,value=t,vertex='1',parent='1',style=f'text;html=1;align=left;verticalAlign=middle;spacing=0;fontSize=11;fontStyle=1;fontColor={clr};')
        ET.SubElement(z,'mxGeometry',**{'as':'geometry','x':str(x),'y':str(y-12),'width':str(w),'height':'17'})
    def arrow(i,src,dst,x,y,x1,p):
        a.line(x,y,x1-6,y,dark,1.5);a.g.add(Polygon([x1,a.h-y,x1-7,a.h-y-4,x1-7,a.h-y+4],fillColor=col(dark),strokeColor=None))
        z=ET.SubElement(root,'mxCell',id=i,parent='1',source=src,target=dst,edge='1',style=f'edgeStyle=orthogonalEdgeStyle;rounded=0;endArrow=block;strokeWidth=1.5;strokeColor={dark};exitX=1;exitY=0.5;entryX=0;entryY={p};')
        ET.SubElement(z,'mxGeometry',**{'as':'geometry','relative':'1'})
    note('n1',10,17,'T - 1 s   /   FREEZE',green,151)
    note('n2',174,17,'T - L   /   PREPARE',green,178)
    note('n3',10,140,'T - 10 ms   /   SAMPLE',amber,158)
    note('n4',371,44,'FPGA LOGIC',dark,160)
    note('n5',539,70,'BY T',dark,110)
    node('u',10,28,139,70,['Prefix state','8 features + flags','Cycle tag'],light,green)
    node('v',174,28,170,70,['MicroBlaze','00 / 01 / 10 / 11','Skip if override certain'],light,green)
    node('w',10,151,139,70,['Latest sample','NS / EW detections','Occupancy flags'],peach,amber)
    node('x',174,151,170,70,['Sample register','Capture independently','Check cycle tag'],peach,amber)
    node('y',371,53,142,143,['Buffered selector','Keep first arrival','Wait for both','Override or index','Register next tick'], '#F0F5F6',dark)
    node('z',539,83,121,83,['Plan register','Plan + tag','On-time flag'],'#F0F5F6',dark)
    arrow('e1','u','v',149,63,174,.5);arrow('e2','v','y',344,63,371,10/143)
    arrow('e3','w','x',149,186,174,.5);arrow('e4','x','y',344,186,371,133/143)
    arrow('e5','y','z',513,124.5,539,.5)
    ET.ElementTree(mx).write(D/'figures'/'Buffered_selector.drawio',encoding='utf-8',xml_declaration=True)
    return a.end('Buffered_selector')
if __name__=='__main__':
    arch();latency()
    if (D/'results/cutoffs.csv').exists():agreement()

