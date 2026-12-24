"""Speaker's PDF and Markdown editions. Run python build_scripts.py.
Windows 10/11, Python 3.10+, reportlab and pypdf. Use FONT_DIR to supply
Microsoft JhengHei, DFKai-SB and Times New Roman font files if needed.
Keep script/, deck/ and web/ adjacent, or request --recording or --talk.
"""
from pathlib import Path
from functools import lru_cache
import argparse,json,os,re
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from pypdf import PdfReader
D=Path(__file__).resolve().parent
FD=Path(os.environ.get('FONT_DIR','C:/Windows/Fonts'))
for family,fn in [('reg','msjh.ttc'),('bold','msjhbd.ttc'),('calli','kaiu.ttf'),('it','timesi.ttf'),('tn','times.ttf')]:
    fm.registerFont(TTFont(family,str(FD/fn),subfontIndex=0))
W,H,M=802,548,42
AW=W-2*M
MILK='#F8F6ED';FOREST='#153C32';BROWN='#7E4B22';BLACK='#182D26';MUTED='#4F665C';LINE='#C4CEC4'
def tc(x):return f'{x//60:02}:{x%60:02}'
def load(path):return json.loads(path.read_text(encoding='utf-8-sig'))
controls='左右鍵翻場　上下鍵調參　空白鍵播放或暫停　F 全螢幕　H 隱藏操作　N 講稿　R 回開頭'
@lru_cache(maxsize=8192)
def runs(t,font):
    # Keep the exact symbols from the slides, including the mathematical minus.
    # The Chinese fonts may lack these characters. Use the same runs for
    # measurement, painting and extraction so the script remains searchable.
    primary=fm.getFont(font).face.charWidths
    fallback=fm.getFont('tn').face.charWidths
    out=[]; start=0; active=font
    for i,ch in enumerate(t):
        if ord(ch) in primary:face=font
        elif ord(ch) in fallback:face='tn'
        else:raise ValueError(f'font {font} lacks {ch!r} ({ord(ch)})')
        if active!=face:
            if i>start:out.append((active,t[start:i]))
            start=i; active=face
    if start<len(t):out.append((active,t[start:]))
    return tuple(out)
@lru_cache(maxsize=8192)
def width(t,font,size):return sum(fm.stringWidth(part,face,size) for face,part in runs(t,font))
def wrap(t,font,size,target):
    # Keep signed numbers, percentages, sensor codes, IDs and units together.
    pieces=re.findall(r'[+−\-]?[0-9A-Za-zα-ω]+(?:[\./:%+,_−\-][0-9A-Za-zα-ω]+)*(?: ?(?:個 clock cycle|號車|毫秒|奈秒|微秒|秒|公尺|筆|拍|輛|個|組|次|趟|種|MHz|ms|ns|µs|μs))?|.',t)
    tokens=[]
    for z in pieces:
        if tokens and (z in '，。、：！？；）」』】〕）〉》）…％,.!?%:)]’”' or tokens[-1][-1] in '「『（【〈《[(“'):tokens[-1]+=z
        else:tokens.append(z)
    rows=[];line=''
    for z in tokens:
        if width(line+z,font,size)>target:
            assert line,'unbreakable token'
            rows.append(line.rstrip());line=''
        line=(line+z).lstrip()
    if line:rows.append(line.rstrip())
    if len(rows)>1 and width(rows[-1],font,size)<size*4.5:
        s=rows[-2];can=[i+1 for i,ch in enumerate(s) if ch in '，。：？！』」' and width(s[i+1:]+rows[-1],font,size)<=target and i>len(s)*.46 and len(s)-i>3]
        if can:
            split=can[0];rows[-1]=(s[split:]+rows[-1]).lstrip();rows[-2]=s[:split]
    return rows
def text(x,y,s,size=16,font='reg',color=BLACK,align='left',italic=False,limit=None):
    if not s:return
    w=width(s,font,size)
    if limit and w>limit:size*=limit/w;w=width(s,font,size)
    left=x-(w if align=='right' else w/2 if align=='center' else 0)
    assert 0<=left and left+w<=W and 0<y<=H,(s,left,w,y)
    c.saveState();c.translate(left,H-y)
    if italic:c.transform(1,0,.11,1,0,0)
    c.setFillColor(HexColor(color));label=c.beginText(0,0)
    for face,part in runs(s,font):
        label.setFont(face,size);label.textOut(part)
    c.drawText(label)
    c.restoreState()
def box(x,y,w,h,color):
    c.setFillColor(HexColor(color));c.rect(x,H-y-h,w,h,stroke=0,fill=1)
def items(rec):
    seq=load(D.parent/('web/narration.json' if rec else 'deck/talk.json'));elapsed=0;rows=[]
    assert len(seq)==(9 if rec else 20)
    for i,r in enumerate(seq):
        t0=elapsed;elapsed+=r['seconds']
        if not rec:assert r['i']==i+1 and r['start']==tc(t0) and r['end']==tc(elapsed)
        paragraphs=re.split(r'\n\s*\n',r['script']) if rec else r['script'].splitlines()
        if rec:assert len(paragraphs)==len(r['marks'])
        rows.append(dict(n=i+1,t0=t0,t1=elapsed,seconds=r['seconds'],title=r['title'] if rec else r['zh'],
                   cue=r['cue'],script=[s.strip().replace('\n','') for s in paragraphs if s.strip()],
                   trans='' if rec else r.get('trans','')))
    assert elapsed==(615 if rec else 1200)
    return rows

def drawpage(r,rows,rec):
    i=r['n'];n=len(rows);total=rows[-1]['t1']
    mdn='場景' if rec else '投影片'
    c.bookmarkPage(f'p{i}');c.addOutlineEntry(f"{i:02}　{tc(r['t0'])}　{r['title']}",f'p{i}',0)
    box(0,0,W,H,MILK)
    text(M,34,'Group 13',17.5,'it',FOREST)
    text(M+106,33,'錄影口白' if rec else '簡報講稿',12.3,'reg',MUTED)
    text(W/2,34,mdn+f"  {i:02} / {n if rec else n+1:02}",13,'bold',FOREST,'center')
    text(W-M-78,34,f"{tc(r['t0'])}   -   {tc(r['t1'])}",17,'tn',FOREST,'right')
    text(W-M,33,f"{r['seconds']} 秒",13,'reg',MUTED,'right')
    box(M,49,AW,.65,LINE)
    text(M,88,r['title'],26.6,'bold',FOREST,limit=AW)
    text(M+1,117,r['cue'],15.8,'calli',BROWN,italic=True,limit=AW-5)
    for fs in (18,17.5,17,16.5,16,15.5,15,14.5,14):
        ld=fs*1.53;gap=fs*.66
        pp=[wrap(s,'reg',fs,AW) for s in r['script']]
        lines=sum(map(len,pp));ht=(lines-1)*ld+gap*(len(pp)-1)+fs
        if ht<=304:break
    else:raise AssertionError(f'page {i} will not fit')
    print('%02d %s pt %2d lines, %s chars, body %.1f pt'%(i,fs,lines,sum(map(len,r['script'])),ht))
    y=141+min(27,max(0,(304-ht)*.16))+fs*.85
    for p in pp:
        for line in p:
            text(M,y,line,fs);y+=ld
        y+=gap
    last=y-ld-gap;assert last<=446,(last,i)
    if rec:
        text(M,461,('只錄製展示視窗，按 P 另開提示稿。' if i==1 else 'P 另開提示稿')+'　M 場景目錄　數字鍵 1 到 9 指定場景',12.1,'reg',BROWN,limit=AW)
        text(M,481,controls,12.1,'reg',MUTED,limit=AW)
    elif r['trans']:
        text(M,479,'轉場' if i<n else '收尾',12.5,'bold',MUTED)
        text(M+45,479,r['trans'],15.4,'calli',BROWN,italic=True,limit=AW-50)
    for k,p in enumerate(rows):
        x0=M+AW*p['t0']/total;x1=M+AW*p['t1']/total
        box(x0,498,x1-x0-(2.1 if k<n-1 else 0),3.0,FOREST if k+1<i else BROWN if k+1==i else LINE)
        c.linkAbsolute('',f'p{k+1}',(x0,H-506,x1,H-493),thickness=0)
    if i<n:
        text(M,527,'下一場' if rec else '下一頁',11.5,'reg',MUTED)
        text(M+48,527,rows[i]['title'],12.2,'reg',FOREST,limit=AW-190)
        c.linkAbsolute('',f'p{i+1}',(M,H-536,W-M-140,H-510),thickness=0)
    else:text(M,527,'錄影結束' if rec else '討論時間',12,'reg',MUTED)
    text(W-M,527,f"{tc(r['t1'])}   /   {tc(total)}",14.2,'tn',FOREST,'right')
    c.showPage()
def generate(rec):
    global c
    r=items(rec)
    name='TrafficAgent_Recording_10min' if rec else 'TrafficAgent_Talk_20min'
    title='TrafficAgent　'+('10 分 15 秒錄影口白' if rec else '20 分鐘簡報講稿')
    pdf=D/(name+'.pdf');md=D/(name+'.md')
    out=['# '+title,'','Group 13　·　Po Sheng Wei　·　Jen Kai Chen　·　Chi Jui Wu','']
    if rec:out.extend(['只錄製展示視窗。按 P 另開提示稿，M 顯示場景目錄，數字鍵 1 到 9 指定場景。','',controls,''])
    c=Canvas(str(pdf),pagesize=(W,H),pageCompression=1,invariant=1)
    c.setTitle(title);c.setAuthor('Po Sheng Wei, Jen Kai Chen, Chi Jui Wu');c.setSubject('固定週期號誌控制的提前運算與末段觀測')
    c.setCreator('TrafficAgent')
    for a in r:
        drawpage(a,r,rec)
        out.extend([f"## {a['n']:02}　{a['title']}",'',f"**{tc(a['t0'])} - {tc(a['t1'])}　{a['seconds']} 秒**",'',f"> {a['cue']}",'','\n\n'.join(a['script']),''])
        if a['trans']:out.extend([f"*{'轉場' if a['n']<len(r) else '收尾'}　{a['trans']}*",''])
    if not rec:
        ref=load(D.parent/'deck/references.json')
        c.bookmarkPage('p21');c.addOutlineEntry('21　參考文獻','p21',0)
        box(0,0,W,H,MILK)
        text(M,34,'Group 13',17.5,'it',FOREST)
        text(M+106,33,'簡報講稿',12.3,'reg',MUTED)
        text(W/2,34,'投影片  21 / 21',13,'bold',FOREST,'center')
        text(W-M,34,'討論備查',13,'bold',FOREST,'right')
        box(M,49,AW,.65,LINE)
        text(M,88,ref['zh'],26.6,'bold',FOREST)
        text(M,117,ref['cue'],15.8,'calli',BROWN,italic=True)
        out.extend(['## 21　參考文獻','',ref['cue'],'',ref['script'],''])
        for k,txt in enumerate(['號誌控制','決策樹','Double DQN','車流模擬']):
            y=162+k*82
            text(M,y,txt,15,'bold',BROWN)
            entry=ref['text'][5+k*2]
            lines=wrap(entry,'tn',15,AW-142)
            assert len(lines)<=3
            for j,line in enumerate(lines):text(M+138,y+20*j,line,15,'tn',BLACK)
            out.extend(['- '+entry])
        box(M,488,AW,.7,LINE)
        text(M,518,ref['script'],13,'reg',MUTED,limit=AW)
        c.showPage()
    c.save();md.write_text('\n'.join(out),encoding='utf-8-sig')
    read=PdfReader(str(pdf))
    def norm(t):return re.sub(r'\s','',t)
    assert len(read.pages)==len(r)+(0 if rec else 1)==len(read.outline)
    for page,item in zip(read.pages,r):
        t=norm(page.extract_text())
        for key in [item['cue'],item['title'],*item['script'],item['trans']]:
            assert norm(key) in t,(item['n'],key,t)
    print('VERIFIED',name,'pages',len(read.pages),'time',tc(r[-1]['t1']),'chars',sum(sum(map(len,q['script'])) for q in r))
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--talk',action='store_true');parser.add_argument('--recording',action='store_true');a=parser.parse_args()
    if a.recording or not a.talk:generate(True)
    if a.talk or not a.recording and (D.parent/'deck/talk.json').is_file():generate(False)

