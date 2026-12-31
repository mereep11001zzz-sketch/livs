from pathlib import Path
import csv,collections as C,math,numpy as np
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parent;B=P.parent
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter='\t'))
def font(n,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',n)
def canvas(h,t,sub):
 im=Image.new('RGB',(1500,h),'#f1f5f4');d=ImageDraw.Draw(im)
 def tx(x,y,s,n=27,c='#224550',b=False):d.text((x,y),s,font=font(n,b),fill=c)
 def card(x,y,w,h):d.rounded_rectangle((x,y,x+w,y+h),radius=18,fill='white')
 d.rectangle((0,0,1500,156),fill='#184b59');tx(40,24,t,44,'white',True);tx(44,93,sub,27,'#d3e9e6')
 return im,d,tx,card
a={r['scenario']:r for r in read(P/'all-daily-scenario-comparison.tsv')}
im,d,tx,card=canvas(1560,'LIVS｜季節と配送から供給を再設計','177国・5億人・365日 × 2年　／　設計シミュレーション')
choices=[('OLD_NEAR','旧作付＋経路比較'),('NEW_NEAR','年総量だけ最適化'),('NEW_PRESERVE','季節倉庫＋加工'),('SEASONAL_OPT_FULL_CYCLE_PRESERVE','月別収穫＋年間備蓄'),('MONTHLY_FRESH_PLANNED','月別生鮮・日別配送'),('MONTHLY_FRESH_PRIORITY_RECOVERY','鮮度優先＋余力配送')]
tx(45,175,'年間需要 190.53百万t（食料5群）',34,b=True)
for i,(key,label) in enumerate(choices):
 x=a[key];v=int(x['consumed'])/1e9;u=int(x['unmet'])/1e9;p=int(x['production'])/1e9;y=240+i*155
 card( forty:=40,y,1420,139);tx(62,y+11,label,30,'#1d5963',True);tx(62,y+65,f'不足 {u:.2f}百万t',26,'#b85e47',True)
 tx(620,y+11,f'生産 {p:.2f}　消費成立 {v:.2f}',27);sx=620;bw=810
 d.rounded_rectangle((sx,y+68,sx+bw,y+103),radius=9,fill='#e9bbb1');d.rounded_rectangle((sx,y+68,sx+bw*v/190.53,y+103),radius=9,fill='#378b7c' if i>=4 else '#6e94a4')
tx(55,1190,'最良比較：96.05% の需要を日別供給で充足',37,'#217462',True)
card(40,1255,1420,221);tx(70,1270,'残る約753万トンの不足',34,'#b85e47',True)
tx(70,1327,'約603万tは畜産・動物性たんぱく。飼料、水、近距離輸送が鍵。',28)
tx(70,1377,'乾燥年では固定作付の生産が大きく低下。気象・設備・実供給は未成立。',27)
tx(55,1500,'総量だけの「不足ゼロ」では合格にしない。数値は設計上の条件試験。',23,'#536e74')
im.save(P/'LIVS-農業季節物流-比較.png')
im,d,tx,card=canvas(1720,'LIVS｜177国の産地・食料供給方針','月別生鮮計画・作付15候補・土地/水/飼料/労働を制約した設計')
r=read(P/'177-country-production-specialization.tsv');cross={x['country_id']:int(x['stable_grid_index']) for x in read(B/'livs-history-society-r05/geo-177-crosswalk.tsv')};g=np.load(B/'livs-minashiro-south-r02/N08-geography-design-r02.npz');own=g['territory'];land=g['land'].astype(bool)
rgb=np.zeros(own.shape+(3,),np.uint8);rgb[:]=[31,82,105];rgb[land]=[175,180,172]
pal=[(185,95,75),(219,165,86),(220,211,142),(104,170,145),(30,113,98)]
vals=[0,30,70,100,200]
for x in r:
 v=float(x['local_coverage_pct']);c=tuple(int(np.interp(v,vals,[z[i] for z in pal])) for i in range(3));rgb[own==cross[x['country_id']]]=c
tx(50,175,'国別の年間生産量 / 国内需要（輸入前）',33,b=True)
im.paste(Image.fromarray(rgb).resize((1380,510),Image.Resampling.NEAREST),(60,230))
for j,(cc,v) in enumerate(zip(pal,vals)):
 x=60+j*270;d.rectangle((x,757,x+46,784),fill=cc);tx(x+56,750,f'{v}%',25)
tx(58,805,'産地と輸入国は異なる。200%以上でも輸送・備蓄の成立が必要。',25)
card(40,863,1420,491)
crop=read(P/'monthly-fresh-optimized/country-crop-sowing-plan.tsv');by=C.Counter()
for x in crop:by[x['profile']]+=int(x['net_kg'])
tx(67,882,'15種の生産プロフィール（設計上の年間可食・飼料量）',32,b=True)
groups=[('水稲・小麦','約1,205万t'),('とうもろこし・いも','約5,119万t'),('野菜・果物','約9,687万t'),('豆・油糧','約1,897万t'),('畜産','約2,771万t'),('専用飼料','約8,151万t')]
for j,(title,sub) in enumerate(groups):
 x=78+(j%2)*695;y=955+(j//2)*118;tx(x,y,title,33,'#217462',True);tx(x,y+49,sub,27)
tx(58,1390,'海面漁業117国・湖周辺24国は調査候補',34,b=True)
tx(58,1445,'魚の資源量・繁殖・漁獲上限は未成立。生産には一切加算しない。',26)
tx(58,1500,'小麦・水稲などの多様性も追加条件として保持。国別食文化は別途照合。',25)
tx(58,1565,'地図は粗い幾何と数値比較。農地の地籍や実際の産地を示すものではない。',24,'#536e74')
im.save(P/'LIVS-177国産地設計.png')
