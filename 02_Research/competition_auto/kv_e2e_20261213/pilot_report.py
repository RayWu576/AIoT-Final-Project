from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor as C
from pathlib import Path
import csv
import sys
o=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent/'figures'
o.mkdir(exist_ok=True,parents=True)
for name,fn in [('r','msjh.ttc'),('b','msjhbd.ttc'),('l','segoeui.ttf'),('s','segoeuib.ttf')]:
    pdfmetrics.registerFont(TTFont(name,'C:/Windows/Fonts/'+fn,subfontIndex=0))
W,H=595.28,841.89
green='#086254';dark='#123B35';fg='#162F36';sub='#44615F';lt='#E8F4EF';rule='#C9DAD5';light='#F3F7F6';gold='#92511C'
name='KV260_Pilot.pdf'
c=canvas.Canvas(str(o/name),pagesize=(W,H),pageCompression=1)
c.setTitle('TrafficAgent | 短提前量與配時決策')
c.setAuthor('TrafficAgent')
def txt(x,y,s,size=10,font='r',color=fg,align='left',limit=None):
    size=float(size)
    wd=pdfmetrics.stringWidth(s,font,size)
    if limit is not None and wd>limit:size*=limit/wd
    wd=pdfmetrics.stringWidth(s,font,size)
    pos=x-(wd if align=='right' else wd/2 if align=='center' else 0)
    assert pos+wd<=W-30 and pos>25 and size>=7.2,(s,pos,wd,size)
    c.setFont(font,size);c.setFillColor(C(color));c.drawString(pos,H-y,s)
def box(x,y,w,h,color):c.setFillColor(C(color));c.rect(x,H-y-h,w,h,fill=1,stroke=0)
def line(x,y,x1,y1,color=rule,width=.6):
    c.setLineWidth(width);c.setStrokeColor(C(color));c.line(x,H-y,x1,H-y1)
def header(p,t,desc):
    box(0,0,W,6,green)
    txt(38,37,'TRAFFICAGENT     /     KV260',10,'s',green)
    txt(W-38,37,'HARDWARE PILOT      /      2026.12.13',9.2,'s',sub,'right')
    line(38,49,W-38,49)
    txt(38,86,t,23,'b',dark,limit=518)
    txt(38,110,desc,10.4,'r',sub,limit=518)
    line(38,798,W-38,798)
    txt(38,817,'EGO-ZX7    /    TrafficAgent    /    KV260           MicroBlaze    /    USB?JTAG',8.4,'l',sub)
    txt(W-38,817,'0%d    /    02'%p,8.8,'s',green,'right')
def section(y,s):txt(38,y,s,13.7,'b',dark)
def para(y,a,b):
    txt(38,y,a,10.3,'r',fg,limit=519)
    if b:txt(38,y+18,b,10.3,'r',fg,limit=519)
def table(y,titles,rows,xs,h=26,colors=None):
    box(38,y,519,h,dark)
    for i,s in enumerate(titles):
        txt(xs[i],y+h*.68,s,9.6,'b','#FFFFFF','right' if i else 'left')
    for j,row in enumerate(rows):
        top=y+(j+1)*h
        if not j%2:box(38,top,519,h,light)
        for i,s in enumerate(row):
            color=(colors or {}).get((j,i),fg)
            txt(xs[i],top+h*.68,s,10.2,'b' if i==0 else ('s' if color in (gold,green) else 'l'),color,'right' if i else 'left')
    line(38,top+h,557,top+h)
def card(y,title,a,b):
    box(38,y,519,77,lt);box(38,y,3,77,green)
    txt(52,y+21,title,12,'b',dark,limit=490)
    txt(52,y+42,a,10.2,'r',fg,limit=490)
    txt(52,y+60,b,10.2,'r',fg,limit=490)
def note(y,s):txt(38,y,s,9.1,'r',sub,limit=518)

from analyze import parse,summary
from collections import Counter
import statistics, math
D=Path(__file__).resolve().parent
mode,raw,cal=parse(D/'board/result.log')
assert mode=='pilot' and len(raw)==768 and not any(r['threshold_uncertain'] for r in raw)
S={(r['method'],r['group']):r for r in summary(raw)}
B={(r['method'],r['group']):r for r in csv.DictReader((D/'board/by_path.csv').open())}
M=[('直接計算','direct'),('單候選核對','validate'),('四候選選取','four')]
assert [S[k,'all']['schedule_miss'] for _,k in M]==[147,150,0]
def ms(us):return f'{float(us)/1000:.2f}'
def late(r):return '20.7 ns' if r['method']=='four' else ms(r['p99_us'])+' ms'
def rate(r):return f"{r['schedule_miss']} / {r['n']}"
def tick(r):return f"{r['p99_ticks']:,}"
header(1,'在 KV260 上，哪些決策能趕上 10 毫秒？','USB/JTAG 實機試驗　｜　256 組輸入 × 3 種架構　｜　MicroBlaze 軟核、軟體雙精度運算、PL 收件暫存器')
card(132,'四候選以較多前置運算，換取固定一拍的末段回應',
     '三種架構最終都算出正確配時。直接計算有 147 筆逾時，單候選核對有 150 筆逾時。四候選的準備',
     '時間最長約 277.58 毫秒，低於可用的 990 毫秒。表格備妥後，全部 256 筆都在最後樣本釋出的下一拍完成。')
section(240,'實測延遲與準時性')
data=[]
for title,k in M:
    v=S[k,'all']; z=B[k,'all']
    data.append([title,('—' if k=='direct' else ms(z['pre_max_us'])+' ms'),tick(v),late(v),rate(v)])
table(255,['架構','前置最大值','末段 P99 拍數','末段 P99','超過 10 ms'],data,[48,232,355,452,548],27,{(2,j):green for j in range(5)})
note(380,'末段自最後樣本在 FPGA 內可讀的時脈邊緣起算，到控制器鎖存最終配時為止。P99 取排序後第 254 筆。')
note(398,'四候選的 20.7 ns 只涵蓋表格就緒後的本地選取與鎖存。感測器傳輸、外部致動與 JTAG 事後回讀不在量測範圍內。')
section(433,'為什麼單候選提早算，仍然多了 3 筆逾時？')
para(456,'單候選在切換前 20 ms 開始，前 10 ms 再核對。它僅有 10 ms 準備，但 150 筆前置工作超出這段時間。',
     '其中 3 筆原本走較慢的神經網路路徑，最新資料卻能直接走較快的分支。軟核必須先完成先前的工作。')
para(503,'以第 28 號樣本為例，最新輸入直接算只要 67.0 µs。單候選先用舊資料算了 61.67 ms，新樣本到達後',
     '仍須等 51.74 ms 才收到配時。兩者都選南北向 16 秒綠燈，但只有直接算能在這一筆趕上期限。')
section(557,'切換前 20 至 10 毫秒間，輸入改變的 28 筆')
data=[]
for label,k in M:
    v=S[k,'recheck'];u=S[k,'changed']
    data.append([label,rate(v),late(v),rate(u)])
table(572,['架構','輸入改變時逾時','這 28 筆的 P99','配時改變時逾時'],data,[48,266,409,548],24)
note(688,'28 筆中的 11 筆改變了配時。樣本數少，此處 P99 等於最大值。輸入改變指 T - 20 至 T - 10 ms 間觀測的差異。')
para(720,'這批試驗刻意納入所有 28 筆輸入更新，另取 228 筆無變化的狀態。這能檢查少見情境的行為，未提供',
     '一般道路逾時機率的估計。每個方法在相同狀態下各量一次，依輸入輪替執行順序。')
note(778,'資料來源　board/result.log、trials.csv、summary.csv、by_path.csv。完整量測保留晚到結果，避免只統計準時的樣本。')
c.showPage()
header(2,'延遲集中在哪一條運算路徑？','依截止時刻的實際輸入，對照原策略的分支條件，將直接計算的 256 筆結果分組。每筆都能對應至原始車流狀態。')
section(145,'直接計算的 147 筆逾時，全部進入神經網路集成分支')
data=[]
for label,k in [('高占用優先','occupancy'),('持續性需求','persistent'),('決策樹與保護規則','guarded_tree'),('神經網路集成','ensemble')]:
    v=B['direct',k]
    def duration(x):return ms(x)+' ms' if float(x)>=1000 else f'{float(x):.2f} µs'
    data.append([label,v['n'],duration(v['post_p50_us']),duration(v['post_max_us']),v['late']])
table(160,['策略分支','輸入數','末段中位數','末段最大值','逾時數'],data,[48,230,356,468,546],26,{(3,j):gold for j in range(5)})
para(318,'此版本使用 32 位元 MicroBlaze，雙精度浮點運算由軟體處理。沒有用同一個處理器與相同實作對照',
     '硬體浮點、量化或其他最佳化，因此只能把結果歸因到這套執行條件，不能推廣為所有 KV260 的表現。')
section(376,'如何公平比較三種方法')
para(401,'三組使用相同的 T - 10 ms 觀測值作為配時參照。Direct 從此時開始完整計算。Validate 先算一組候選，',
     '核對兩方向的偵測位元與高占用旗標。如果前置還未完成，餘下工作算入末段。')
para(448,'Four 由軟核產生四種輸入的候選。高占用已確定時，依既有規則略過備表。最後由 PL 套用高占用規則',
     '或用實際偵測值查表。量測壓縮了空等時間，另核對前置是否能在 T - 1 s 至 T - 10 ms 的 990 ms 內完成。')
card(489,'對論文的建議',
     '把研究主軸放在低運算能力控制器如何保留最後一筆資訊，並讓配時準時送達。先報告工作量與截止條件，',
     '再用四候選做實機案例。若要主張相較於 ARM 也能改善延遲，需另做同板 ARM 與相同策略的對照。')
section(599,'時脈、資料完整性與硬體範圍')
para(623,'起訖時脈估計為 48.246 與 48.254 MHz，換算採平均 48.250 MHz。10 ms 對應 482,457 拍。依兩次讀取',
     '前後的主機時間估算，時脈範圍約 48.196 至 48.296 MHz。此範圍內沒有樣本改變準時判定。')
para(673,'三個方法共 768 筆收件結果，皆通過序號、方法、配時與樣本核對。伺服器完成並正常退出。Windows',
     '最末一步因 LF 換行誤判未完成，已重現原因並獨立解析未修改的原始紀錄。')
para(722,'Vivado 2025.2 完整映像使用 3,306 LUT、4,281 FF、46.5 BRAM、12 URAM 與 3 DSP。含輸入、軟核、',
     '記錄與除錯電路。100 MHz 是布局繞線約束，資源量為整體試驗平台用量，個別方法的面積差額尚未量測。')
note(777,'測試僅暫時載入 KV260 的 PL，未重設 ARM 或寫入開機快閃記憶體。測試輸入來自單一路口 SUMO 模擬。')
c.showPage();c.save()
