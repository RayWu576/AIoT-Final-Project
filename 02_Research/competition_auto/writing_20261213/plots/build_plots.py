"""Build TrafficAgent's vector figures and matched LaTeX tables from five CSV files."""
from pathlib import Path
import argparse, csv, shutil, subprocess, xml.etree.ElementTree as ET
from reportlab.graphics import renderPDF, renderSVG
from reportlab.graphics.shapes import Drawing, Rect, Line, String, Circle, PolyLine
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT=Path(__file__).resolve().parent
arg=argparse.ArgumentParser(description=__doc__)
arg.add_argument('--data',type=Path,default=ROOT/'data')
arg.add_argument('--out',type=Path,default=ROOT)
arg.add_argument('--png-width',type=int,default=2600,help='Width in pixels. 0 for vector formats only')
arg.add_argument('--fonts',type=Path,default=Path('C:/Windows/Fonts'),help='Folder with times.ttf, timesbd.ttf and timesi.ttf')
opt=arg.parse_args()
F=opt.out/'figures'
B=opt.out/'tables'
for d in [F,B]:d.mkdir(parents=True,exist_ok=True)
def rows(name):
    with (opt.data/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
T=['Times-Roman','Times-Bold','Times-Italic']
for i,nm in enumerate(('times','timesbd','timesi')):
    fn=opt.fonts/(nm+'.ttf')
    if fn.is_file():
        T[i]='Face'+str(i)
        pdfmetrics.registerFont(TTFont(T[i],str(fn)))
INK='#183C33';FOREST='#185342';BROWN='#8A4924';RULE='#D3DDD6';MID='#49605A';LT='#E7EFE9'
C=HexColor
class Paper:
    def __init__(self,h):
        self.w=520;self.h=h;self.g=Drawing(self.w,h)
        self.g.add(Rect(0,0,self.w,h,strokeColor=None,fillColor=C('#FFFFFF')))
    def txt(self,x,y,s,sz=16,f=0,c=INK,a='start'):
        s=str(s)
        n=pdfmetrics.stringWidth(s,T[f],sz)
        left=x-{'start':0,'middle':n/2,'end':n}[a]
        if left<0 or left+n>self.w or not sz*.7<=y<=self.h-2:raise ValueError((s,left,n,x,y))
        self.g.add(String(x,self.h-y,s,fontName=T[f],fontSize=sz,fillColor=C(c),textAnchor=a))
    def line(self,x,y,z,w,color=RULE,d=0.8,dash=None):
        self.g.add(Line(x,self.h-y,z,self.h-w,strokeColor=C(color),strokeWidth=d,strokeDashArray=dash))
    def dot(self,x,y,c,r=4,square=False):
        if square:self.g.add(Rect(x-r,self.h-y-r,r*2,r*2,fillColor=C(c),strokeColor=None))
        else:self.g.add(Circle(x,self.h-y,r,strokeColor=None,fillColor=C(c)))
    def save(self,name):
        p=F/name
        renderPDF.drawToFile(self.g,str(p)+'.pdf',title=name.replace('_',' '),author='TrafficAgent')
        renderSVG.drawToFile(self.g,str(p)+'.svg')
        xml=p.with_suffix('.svg').read_text(encoding='utf-8')
        for n in T:xml=xml.replace('font-family: '+n+';',"""font-family: 'Times New Roman', Times, serif;"""+['','font-weight:bold;','font-style:italic;'][T.index(n)])
        p.with_suffix('.svg').write_text(xml,encoding='utf-8')
        ET.parse(p.with_suffix('.svg'))
        if opt.png_width:
            if not shutil.which('pdftoppm'):raise SystemExit('PNG export needs pdftoppm. Rerun with --png-width 0 for PDF and SVG.')
            subprocess.run(['pdftoppm','-png','-scale-to',str(opt.png_width),'-singlefile',str(p)+'.pdf',str(p)],check=True)
            b=p.with_suffix('.png').read_bytes()
            assert b.startswith(b'\x89PNG') and int.from_bytes(b[16:20],'big')==opt.png_width
def table(name,desc,headers,body,cols):
    src=[r'% Requires \usepackage{booktabs} in the preamble.',r'\begin{table}[t]',r'\centering',r'\caption{'+desc+'}',r'\label{tab:ta-'+name.replace('_','-')+'}',r'\small',r'\setlength{\tabcolsep}{3.5pt}',r'\begin{tabular}{@{}'+cols+'@{}}',r'\toprule',' & '.join(headers)+r' \\',r'\midrule']
    for row in body:src.append(' & '.join(str(x) for x in row)+r' \\')
    src.extend([r'\bottomrule',r'\end{tabular}',r'\end{table}'])
    (B/(name+'.tex')).write_text('\n'.join(src)+'\n',encoding='utf-8')
def cutoffs():
    m=rows('cutoffs')
    assert len(m)==8 and all(int(r['n'])==7296 for r in m)
    v=sorted([(int(r['early_ms']),int(r['different_from_full']),100*int(r['different_from_full'])/7296) for r in m])
    assert all(abs(float(r['different_pct'])-100*int(r['different_from_full'])/7296)<0.00001 for r in m)
    a=Paper(319);X=lambda p:93+p*34
    a.txt(10,20,'Cutoff (ms)',15,1);a.txt(230,20,'Plan disagreement (%)',17,1,INK,'middle')
    a.txt(425,20,'Count',16,1,INK,'end');a.txt(508,20,'Share',16,1,INK,'end')
    a.line(10,30,510,30,FOREST,1.3)
    for p in range(0,9,2):
        a.line(X(p),33,X(p),266,MID if not p else RULE)
        a.txt(X(p),283,p,15,0,MID,'middle')
    for i,(h,n,p) in enumerate(v):
        y=47+i*30;co=BROWN if h==300 else FOREST
        a.txt(53,y+5,h,16,int(h in (10,300)),co,'end')
        a.line(X(0),y,X(p),y,co,2)
        a.dot(X(p),y,co,4.4,h==300)
        a.txt(425,y+5,n,16,int(h in (10,300)),co,'end')
        a.txt(508,y+5,f'{p:.3f}%',16,int(h in (10,300)),co,'end')
    a.txt(11,309,'Each cutoff uses the same 7,296 states. The reference observes up to T.',15,2,MID)
    a.save('01_cutoff')
    table('01_cutoff',r'Plan disagreement with full observation at $T$ across 7,296 matched states. The last sample arrives $h$~ms before $T$.',[r'$h$ (ms)','Different plans',r'Share (\%)'],[(h,n,f'{p:.3f}') for h,n,p in v],'rrr')
def timing():
    m=rows('thresholds');assert len(m)==256 and len({r['slot'] for r in m})==256
    f=float(rows('calibration')[0]['hz_est']);W=round(f/100)
    durations=[int(r['pre_ticks']) for r in m]
    def count(L):
        d=round(L*f/1000);s=d-W
        nr=sum(t>s for t in durations);late=sum(max(s,t)+1>d for t in durations)
        return nr,nr-late,late
    rtl=rows('rtl_summary');assert len(rtl)==11
    checked=[]
    for r in rtl:
        l=int(r['lead_ms']);nr,c,miss=count(l)
        assert [256,nr,c,miss]==[int(r[k]) for k in ('n','not_staged_by_sample','recovered','deadline_misses')]
        checked.append((l,nr,c,miss))
    a=Paper(322);X=lambda v:51+440*(v-230)/70;Y=lambda n:250-188*n/160
    a.txt(12,19,'Cases out of 256',17,1)
    for x,c,word,dash in [(161,BROWN,'Not ready at sample',[5,3]),(350,FOREST,'Missed deadline',None)]:
        a.line(x,14,x+26,14,c,2.7,dash);a.txt(x+33,19,word,16,1,c)
    for n in [0,40,80,120,160]:
        a.line(X(230),Y(n),X(300),Y(n));a.txt(41,Y(n)+5,n,15,0,MID,'end')
    for l in range(230,301,10):
        x=X(l)
        if l in [250,280,300]:a.line(x,Y(0),x,Y(160),RULE,1.1,[3,3])
        a.line(x,Y(0),x,Y(0)+5,MID)
        a.txt(x,272,l,15,int(l in [250,280,300]),INK,'middle')
    for i,clr,dash in [(0,BROWN,[5,3]),(2,FOREST,None)]:
        # Show numerical clock thresholds P+W and P+1 in time units.
        # Discrete RTL tests below use nearest-tick conversion of each launch lead.
        v=sorted([(t+(W if i==0 else 1))*1000/f for t in durations]);n=sum(t>230 for t in v)
        pts=[X(230),a.h-Y(n)]
        for t in v:
            if t<=230 or t>300:continue
            pts.extend([X(t),a.h-Y(n),X(t),a.h-Y(n-1)]);n-=1
        pts.extend([X(300),a.h-Y(n)])
        a.g.add(PolyLine(pts,strokeColor=C(clr),strokeWidth=2.35,strokeDashArray=dash,strokeLineJoin=1))
        for l in (250,280,300):
            value=count(l)[i]
            if l==300 and i==0:continue
            a.dot(X(l),Y(value),clr,3.6,i==0)
    a.txt(X(250)+1,Y(count(250)[0])-11,count(250)[0],16,1,BROWN,'middle')
    a.txt(X(250)-2,Y(count(250)[2])+30,count(250)[2],16,1,FOREST,'middle')
    a.txt(X(280)+10,Y(count(280)[0])-4,count(280)[0],16,1,BROWN)
    a.txt(X(280),Y(0)-12,count(280)[2],16,1,FOREST,'middle')
    a.txt(X(300),Y(0)-12,count(300)[2],16,1,FOREST,'middle')
    a.txt(265,297,'Preparation lead L (ms)',17,1,INK,'middle')
    a.txt(260,316,'Paired timing replay. The last sample arrives 10 ms before the deadline.',15,2,MID,'middle')
    a.save('02_timing')
    table('02_timing',r'RTL replay of the same 256 preparation durations per lead. A recovered case lacks a table at sampling but reaches the register by the deadline. The cutoff is fixed at 10~ms.',[r'$L$ (ms)','Not ready','Recovered','Missed'],checked,'rrrr')
def delay():
    m={(r['sample'],r['metric']):r for r in rows('closed_loop')}
    vals=[];a=Paper(346);X=lambda v:163+2.06*(v+20)
    a.txt(10,19,'Trips',16,1);a.txt(266,19,'Delay difference (ms)',16,1,INK,'middle');a.txt(508,19,'Mean [95% CI]',16,1,INK,'end')
    a.line(10,30,510,30,FOREST,1.2)
    for x in range(-20,81,20):
        a.line(X(x),42,X(x),262,MID if x==0 else RULE,1.25 if x==0 else .6,[3,3] if x==0 else None)
        a.txt(X(x),282,str(x),15,0,MID,'middle')
    for i,(metric,label) in enumerate([('network','All vehicles'),('first','First arrivals')]):
        y=55+116*i;co=FOREST if i==0 else BROWN
        a.txt(10,y,label,17,1,co)
        for j,(sample,title) in enumerate([('all','All pairs'),('no_braking_either','No warnings')]):
            r=m[sample,metric];n=int(r['vehicles']);v,lo,hi=[1000*float(r[k]) for k in ['delta_s','lower_s','upper_s']];assert -20<lo<=v<=hi<80
            a.txt(10,y+26+39*j,title+f' ({n:,})',14.5,0)
            ys=y+21+39*j
            a.line(X(lo),ys,X(hi),ys,co,2)
            for z in (lo,hi):a.line(X(z),ys-6,X(z),ys+6,co,1.5)
            a.dot(X(v),ys,co,4.3,bool(j))
            a.txt(508,ys+5,f'{v:.1f} [{lo:.1f}, {hi:.1f}]',15.5,0,co,'end')
            vals.append([('All' if i==0 else 'First'),('All' if j==0 else 'Clean'),f'{n:,}',f'{v:.1f}',f'$[{lo:.1f}, {hi:.1f}]$'])
        if not i:a.line(10,141,510,141)
    a.txt(10,308,'Positive values indicate less delay at 10 ms than at 300 ms.',15,2,MID)
    a.txt(10,332,'The sensitivity analysis excludes pairs with any emergency braking warning.',15,2,MID)
    a.save('03_delay')
    table('03_delay',r'Closed-loop delay per vehicle at the 300~ms cutoff minus delay at 10~ms, with paired seed bootstrap intervals. Clean pairs have no emergency braking warnings in either run. First refers to late arrivals after a quiet period.',[r'Group',r'Pairs',r'Trips',r'Mean (ms)',r'95\% CI (ms)'],vals,'llrrr')
cutoffs();timing();delay()
print('PASS: three figures and three tables, including agreement with all eleven RTL timing checks.')


