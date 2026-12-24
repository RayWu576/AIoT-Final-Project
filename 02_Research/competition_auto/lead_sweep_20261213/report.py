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
name='KV260_LeadSweep.pdf'
c=canvas.Canvas(str(o/name),pagesize=(W,H),pageCompression=1)
c.setTitle('TrafficAgent | 運算提前量與交通觀測')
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
    txt(W-38,37,'TIMING STUDY      /      2026.12.13',9.2,'s',sub,'right')
    line(38,49,W-38,49)
    txt(38,86,t,23,'b',dark,limit=518)
    txt(38,110,desc,10.4,'r',sub,limit=518)
    line(38,798,W-38,798)
    txt(38,817,'EGO-ZX7    /    TrafficAgent    /    KV260           MicroBlaze    /    USB / JTAG',8.4,'l',sub)
    txt(W-38,817,'0%d    /    04'%p,8.8,'s',green,'right')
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


from figures import arch,latency,agreement,data
from reportlab.graphics import renderPDF
from pathlib import Path
D=Path(__file__).resolve().parent
def plot(g,x,y,w):
    z=w/g.width
    c.saveState();c.translate(x,H-y-g.height*z);c.scale(z,z);renderPDF.draw(g,c,0,0);c.restoreState()
ls={int(z['early_ms']):z for z in data('cutoffs')}
bs={int(z['early_ms']):z for z in data('paired_seed')}
a=ls[300];b=bs[300];y=a['different_from_full'];e=float(a['different_pct'])
feas={int(z['lead_ms']):z for z in data('sweep')}
mm=data('measured')
assert len(ls)==8 and mm[2]['pre_max_ms'].startswith('277.578')
header(1,'提前備表，保留最後一次車流觀測','研究問題　｜　固定週期邊界不變時，能否把耗時運算移到前面，仍採用切換前 10 ms 的資料？')
card(132,'建議先驗證提前 300 ms 備表，切換前 10 ms 取樣',
     f'若在切換前 300 ms 就決定配時，7,296 個狀態中有 {y} 個與完整觀測的結果不同。若先準備四種',
     '可能結果，保留最後一次觀測再選，差異降至 7 個。這個改善來自較晚取樣，準備工作可以提前。')
section(237,'一個週期，三個時間點')
para(260,'以 T 表示 30 秒週期的交界。最後一段黃燈在第 27 至 29 秒，接著是 1 秒全紅。T 前 1 秒固定已知特徵，',
     'T 前 L 毫秒開始備表，T 前 10 毫秒讀取最新偵測與占用旗標。整個流程只決定下一週期的綠燈分配。')
plot(arch(),38,295,519)
note(500,'圖 1　新架構允許資料和候選表以任意順序到達。緩衝與期限判斷已通過 RTL 模擬，尚待整合上板。')
section(534,'KV260 實機的 256 組配對測試')
table(549,['方法','前置最大值','末段 P99','超過 10 ms'],[
    ['最後才算','0 ms','69.48 ms','147 / 256'],
    ['單候選核對','69.86 ms','126.93 ms','150 / 256'],
    ['四候選已備妥','277.58 ms','20.73 ns','0 / 256 *']],[49,305,422,546],25)
para(673,'* 原板在候選表完成後再等 256 拍才釋出樣本。20.73 ns 是樣本可讀至板內暫存器鎖存的一拍。沒有量到',
     '感測器傳輸、外部控制器確認或燈號切換。單候選在 T 前 20 ms 起算，最後樣本到達時可能仍在計算。')
para(725,'平台為 KV260 可程式邏輯內的 MicroBlaze 軟核，雙精度由軟體執行。USB/JTAG 用於載入和回讀。',
     '共 768 筆板上紀錄，刻意納入全部 28 個末段輸入改變的案例。各比例只描述這批測試樣本。')
note(778,'資料依據　data/result.log、results/measured.csv。統計量依實測時脈換算，P99 採排序後第 254 筆。')
c.showPage()
header(2,'何時開始備表才來得及？','時序回推與 RTL 重播　｜　固定在 T 前 10 ms 取樣，僅調整備表開始時間。每個條件使用同一組 256 筆資料。')
plot(latency(),38,128,519)
note(385,'圖 2　橘線為取樣時尚未備妥的筆數，綠線為暫存樣本後仍錯過 T 的筆數。兩者之差是成功趕上的筆數。')
zs=[1000,500,300,288,280,278,277,250,100]
table(404,['提前量 L','取樣時未備妥','暫存後趕上','逾時','最小備表餘裕'],[[str(l)+' ms',*[feas[l][k] for k in ['not_ready','recovered','buffered_miss']],f"{float(feas[l]['min_ready_slack_ms']):+.2f} ms"] for l in zs],[49,239,341,415,546],21.5,{(2,j):green for j in range(5)}|{(6,3):gold,(7,3):gold})
note(637,'餘裕是最後樣本到達前還能多花的時間。負值代表表格晚到，仍可能在週期交界前完成。')
section(668,'為何用 300 ms 當主測點、280 ms 當壓力測點？')
para(691,'最慢備表為 13,393,127 拍，約 277.58 ms。提前 300 ms 可用 290 ms，最少還有 12.42 ms。以校正',
     '區間低端換算約剩 12.11 ms。若改用 288 ms，名目餘裕只剩 0.42 ms。這些數字都沒涵蓋讀取前綴的成本。')
para(742,'提前 280 ms 時，46 筆需暫存，最慢仍早於 T 約 2.42 ms。提前 278 ms 時僅剩 0.42 ms，再少 1 ms',
     '就有 4 筆逾時。這是目前樣本的邊界。其他模型、時脈或板端 I/O 都需要重新量測。')
c.showPage()
header(3,'越晚讀取資料，配時會差多少？','SUMO 同狀態比較　｜　48 個種子 × 4 種需求 × 2 種方向 × 19 次決策。時間解析度為 10 ms。')
section(146,'假設在各時間點就停止觀測')
rd=[]
for k,t in ls.items():
    rd.append([str(k)+' ms',t['input_changes_to_10'],t['plan_changes_to_10'],t['different_from_full'],f"{float(t['different_pct']):.3f}%"])
table(162,['距 T','輸入異於 10 ms','配時異於 10 ms','配時異於 T','與 T 差異率'],rd,[49,235,361,455,547],24,{(1,i):gold for i in range(5)}|{(7,i):green for i in range(5)})
note(398,'T 為完整觀測下同一策略的決策。配時不同代表資訊截斷造成分歧，無法據此判斷哪個配時更好。')
para(426,f"把截點從 300 ms 延到 10 ms，差異率減少 {float(b['excess_disagreement_vs_10_pp']):.2f} 個百分點。依種子配對重抽 10,000 次，95% 區間為",
     f"{float(b['lower_025_pp']):.2f} 至 {float(b['upper_975_pp']):.2f} 個百分點。這些統計取自相同的完整觀測軌跡，沒有讓早期配時改變後續車流。")
section(481,'額外運算換到了什麼？')
para(505,'南北與東西向各有一個二元偵測值，合計四種組合。最後若觸發高占用規則，優先套用該規則。已有',
     '1,553 筆能提早確定會套用，故其餘 5,743 筆共計算 22,972 個候選，平均每筆 3.15 個。')
para(554,f"若在 T 前 300 ms 只先算一組，最後核對輸入，則 {a['input_changes_to_10']} 筆需要重算。其中 {a['rechecks_ensemble_path']} 筆會走神經網路路徑。",
     '這是依輸入與程式分支計數。尚未量到此設定的單候選延遲，不能用第 1 頁的 20 ms 結果取代。')
section(611,'論文結論與下一個實驗')
para(635,'研究主軸可定為固定運算期限下的觀測新鮮度與計算成本。先前 100 ms 與 10 ms 閉迴路比較中，每車',
     '平均延誤的差值約為 -3.1 ms，95% 區間為 -32.1 至 +27.8 ms，尚無法確認延誤改善。')
para(685,'資料只記錄模擬偵測與占用，缺少搶黃燈、異常車速和事故標註。建議以週期末的新偵測為情境，',
     '維持既有黃燈和全紅時間。這組實驗能回答是否趕得上、是否保留配時一致性，無法推出交通安全成效。')
para(735,'下一步將取樣計時器與備表完成訊號分離，實測 300、280、250 ms，並在相同起算點重測單候選。',
     '另以未篩選資料與新種子驗證。每筆記錄起算、表格到達、樣本、收件及逾時，對照相同期限。')
note(779,'依據　results/cutoffs.csv、paired_seed.csv、work.csv 及 data/prior_closed_loop.csv。延誤差值取 100 ms 減 10 ms。')
c.showPage()



closed=data('closed_loop')
assert len(closed)==4
header(4,'配時更一致，車輛就會少等嗎？','閉迴路模擬　｜　把兩個觀測截點的配時各自套回交通模擬，讓每一輪決策影響後續車流。假設配時都能準時送達。')
card(132,'全體車輛平均少等 25.7 ms，統計區間仍包含零',
     '同一批需求共 174,856 趟車次。切換前 300 ms 定案時，平均每車延誤 17.8617 秒。延至 10 ms 前',
     '定案是 17.8360 秒。各情境有好有壞，384 組中有 118 組總延誤降低、114 組增加、152 組不變。')
section(236,'同一批需求下，兩種觀測截點的差異')
labels=['全體車次','末秒首車','全體，排除急煞警告','首車，排除急煞警告']
rr=[]
for name,r in zip(labels,closed):
    rr.append([name,f"{int(r['vehicles']):,}",f"{float(r['mean300_s']):.4f}",f"{float(r['mean10_s']):.4f}",f"{1000*float(r['delta_s']):+.1f}",f"{1000*float(r['lower_s']):+.1f} ~ {1000*float(r['upper_s']):+.1f}"])
table(251,['樣本','車次','300 ms (s)','10 ms (s)','差 (ms)','95% 區間 (ms)'],rr,[47,218,298,374,444,548],25)
note(395,'差值為 300 ms 減 10 ms，正值代表較晚取樣的延誤較低。延誤包括停等和車輛等待進入模擬路網的時間。')
note(411,'依 48 個種子整組配對重抽 10,000 次。排除兩邊任一軌跡出現急煞警告的配對後，保留 296 組情境。')
section(446,'為什麼還要單獨看末秒首車？')
para(471,'針對先前 5 秒沒有偵測到車、最後 1 秒才出現車輛的方向，每個週期挑出最早符合條件的一輛車。',
     '以完整觀測軌跡固定車號，兩種做法追蹤同一輛。這可檢視突然出現的新需求，沒有假設車輛搶黃燈。')
para(522,'484 輛中，22 輛少等、11 輛多等、451 輛不變。平均差 39.3 ms，但排除有急煞警告的情境後，',
     '估計值降至 25.9 ms，區間跨零。篩選也改變了車流組成，因此這項分組結果只適合描述為探索性觀察。')
section(580,'寫作時如何使用這組結果')
para(604,'主結果放在配時與期限。以 300 ms 作為備表起點，仍保留到 T 前 10 ms 的觀測，讓最耗時的計算與',
     '最後取樣分開。閉迴路只作為交通影響的補充，沒有充分證據支持普遍縮短等候時間或降低事故率。')
para(655,'可直接放入英文摘要的結論句如下。','')
box(38,670,519,70,lt)
for j,st in enumerate(['Preparing four candidate plans allowed the controller to retain a later observation cutoff in', 'timing replay. The later cutoff improved agreement with the full-window policy, while the', 'paired simulations did not establish a reduction in mean network delay.']):
    txt(50,689+18*j,st,10.6,'l',dark,limit=493)
note(762,'768 組策略與情境的組合中，525 組的 19 次配時全部與原軌跡一致，沿用同一軌跡。另 243 組重新執行。')
note(779,'閉迴路的 768 組與 KV260 的 768 筆實測是兩份不同資料。完整數據見 results/closed_loop.csv。')
c.showPage();c.save()


