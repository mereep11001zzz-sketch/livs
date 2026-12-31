from pathlib import Path
import csv,json,numpy as np
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parent;B=P.parent
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter='\t'))
def font(n,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',n)
def canvas(h,t,sub):
 im=Image.new('RGB',(1500,h),'#f1f5f6');d=ImageDraw.Draw(im)
 def tx(x,y,s,n=27,c='#244854',b=False):d.text((x,y),s,font=font(n,b),fill=c)
 def card(x,y,w,h):d.rounded_rectangle((x,y,x+w,y+h),radius=18,fill='white')
 d.rectangle((0,0,1500,150),fill='#173e51');tx(42,22,t,48,'white',True);tx(45,92,sub,27,'#d3e9ef')
 return im,d,tx,card
im,d,tx,card=canvas(1900,'LIVS｜365日制の気候と食料','177国・約147.7万領域セル／南凪諸島R02反映　設計感度・未実証')
g=np.load(P/'world-climate-proxy.npz');geo=np.load(B/'livs-minashiro-south-r02/N08-geography-design-r02.npz');land=geo['land'].astype(bool)
def field(arr,pal,vals):
 rgb=np.empty(arr.shape+(3,),np.uint8);rgb[:]=[29,72,92];rgb[land]=[175,180,174]
 mask=np.isfinite(arr)
 for j in range(3):rgb[:,:,j][mask]=np.interp(arr[mask],vals,np.array(pal)[:,j]).astype(np.uint8)
 return Image.fromarray(rgb).resize((1380,490),Image.Resampling.NEAREST)
pal1=[(128,168,207),(212,230,233),(104,181,147),(211,194,105),(208,114,72)]
vals1=[-25,-5,10,22,34];pal2=[(208,164,100),(226,205,123),(164,210,159),(76,158,151),(45,85,144)];vals2=[100,400,800,1400,2300]
tx(50,175,'年平均気温｜緯度・標高・海洋緩和の設計',32,b=True);im.paste(field(g['annual_air_C'],pal1,vals1),(60,231))
for j,(p,v) in enumerate(zip(pal1,vals1)):
 x=65+j*272;d.rectangle((x,739,x+45,766),fill=p);tx(x+55,732,f'{v}℃',24)
tx(60,785,'低温高地・極域と温暖な低緯度を区別。灰色は対象177国の領域外。',24)
tx(50,840,'年間降水量｜海岸距離・緯度帯・季節の感度',32,b=True);im.paste(field(g['annual_rain_mm'],pal2,vals2),(60,894))
for j,(p,v) in enumerate(zip(pal2,vals2)):
 x=65+j*272;d.rectangle((x,1400,x+45,1427),fill=p);tx(x+55,1393,f'{v}mm',24)
tx(60,1445,'降水・雪・雪解け・取水を分離。風・海流・実際の降水は未検証。',24)
card(55,1500,1390,339);tx(80,1517,'気候 → 生育 → 水源 → 倉庫 → 輸送 → 食卓',33,'#216d61',True)
for j,(a,b) in enumerate([('12か月・365日','季節で気温と雨が変わる'),('5食料群','生育の適期・必要水量'),('水・農地・人員','同じ雨を二重計上しない'),('365日需給','在庫・期限・輸送遅延')]):
 x=85+(j%2)*680;y=1575+(j//2)*112;tx(x,y,a,30,'#1f7182',True);tx(x,y+42,b,25)
im.save(P/'LIVS-365日気候設計.png')
# supply comparison, with annual vs temporally delivered
im,d,tx,card=canvas(1550,'LIVS｜食料は年合計だけでは足りない','5億人・年190.53百万tの需要／日別消費・週次配送・有限在庫の設計試験')
r=read(P/'scenario-audit.tsv');labels=['標準気候','乾燥・高温','湿潤・低温','標準＋輸送半減','標準＋備蓄拡張']
colors=['#3d8c82','#c97054','#668ba9','#967ba3','#338caa']
tx(48,180,'年需要 190.53百万t',36,b=True);d.rectangle((48,244,1450,250),fill='#c5dadc')
def mt(v):return int(v)/1e9
for i,x in enumerate(r):
 y=275+i*148;card(43,y,1410,135);tx(70,y+10,labels[i],30,b=True)
 produced=mt(x['production']);consumed=mt(x['consumed']);unmet=mt(x['unmet'])
 sx=390; bw=870;limit=190.53
 d.rounded_rectangle((sx,y+65,sx+bw,y+98),radius=10,fill='#f0d8d0')
 if consumed:d.rounded_rectangle((sx,y+65,sx+bw*consumed/limit,y+98),radius=10,fill=colors[i])
 tx(70,y+60,f'不足 {unmet:.2f}百万t',25,'#b65a46',True)
 tx(sx,y+10,f'生産 {produced:.2f}　消費成立 {consumed:.2f}',28)
 tx(1280,y+10,f"{int(x['countries_unmet'])}国",28,'#b65a46',True)
tx(60,1040,'倉庫拡張だけでも不足は約7.93百万t減るが、未解決。',29,'#246e65',True)
tx(60,1090,'生鮮品は長距離輸送で期限超過。半減輸送の結果も経路選択依存。',25)
card(50,1150,1400,315);tx(75,1170,'優先して詰める3条件',35,b=True)
for i,t in enumerate(['① 産地を気候・水源に合わせて再配分（作物単位・飼料含む）','② 収穫期から端境期までの備蓄、加工・冷蔵と食品期限','③ 生鮮品は近い供給元を優先する輸送計画・災害時の代替']):
 tx(78,1240+i*62,t,27)
tx(60,1495,'数値は合成試験。実際の気候・作物・輸送設備・供給成立を示すものではない。',23,'#526b72')
im.save(P/'LIVS-365日食料供給比較.png')
