from pathlib import Path
import csv,json,numpy as np,collections as C
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).parent;B=P.parent;A=json.loads((P/'audit.json').read_text());V=json.loads((P/'network-verification.json').read_text())
fp='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';fb='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def t(n):return list(csv.DictReader((P/n).open(),delimiter='\t'))
def font(z,b=False):return ImageFont.truetype(fb if b else fp,z)
def cv(h,tl,sub):
 im=Image.new('RGB',(1500,h),'#f1f5f8');d=ImageDraw.Draw(im)
 def tx(x,y,s,z=29,c='#203a49',bold=False):d.text((x,y),s,font=font(z,bold),fill=c)
 def card(x,y,w,h,c='#fff'):d.rounded_rectangle((x,y,x+w,y+h),radius=18,fill=c)
 d.rectangle((0,0,1500,170),fill='#17384b');tx(50,25,tl,50,'white',True);tx(54,100,sub,27,'#d6e8ed')
 return im,d,tx,card
im,d,tx,card=cv(1620,'LIVS｜生産・水・資源を逆算','177国の数量設計候補　実際の気候・農場・設備・供給は未検証')
tx(56,207,'01　食料は労働だけでなく、農地・水に制約される',34,'#1d4057',True)
card(50,268,1400,350)
n=A['base_meal_demand'];target=A['scenarios']['TARGET']['net_food_equiv']
data=[('世界需要',n),('低条件',A['scenarios']['LOW']['net_food_equiv']),('標準条件',A['scenarios']['BASE']['net_food_equiv']),('高条件',A['scenarios']['HIGH']['net_food_equiv']),('TARGET条件',target)]
for i,(lab,v) in enumerate(data):
 y=290+i*61;tx(74,y,lab,28);left=345;w=int(v/target*900);d.rounded_rectangle((left,y+6,left+max(2,w),y+39),radius=8,fill='#4a9b83' if v>=n else '#c36c58');tx(1268,y,f'{v/1e8:,.0f}億',25,'#315c70',True)
tx(55,646,'高条件から従事者生産性とha収量を＋26%で逆算',31,'#276a5f',True)
tx(55,697,'8国の候補拠点を除いても世界集計需要の5%余裕を満たす仮条件。',25)
tx(56,760,'02　水・エネルギー・材料の必要量も別計算',34,'#1d4057',True)
for i,(big,lab,sub) in enumerate([('97.9億m³','90日渇水時の貯留','貯留地点・水収支未検証'),('1,641 TWh','世界年発電需要','常時電源のピーク不足264GW候補'),('2.736億t','年原材料需要','鋼材、セメント、木材等')]):
 x=50+i*475;card(x,820,450,195);tx(x+21,838,big,44,'#287888',True);tx(x+21,905,lab,28);tx(x+21,962,sub,22,'#596e7d')
tx(56,1062,'03　有限物流で食料を届ける条件',34,'#1d4057',True)
card(50,1120,1400,255)
for i,(big,l,col) in enumerate([('7,503万t','純配送量候補','#24796a'),('229,016台','専用トラック必要量','#426d9c'),('491隻','専用船の必要量','#426d9c')]):
 x=75+i*467;tx(x,1149,big,42,col,True);tx(x,1217,l,27)
tx(75,1282,'食料に容量6割。他貨物4割を確保したうえで、232辺の経路形状を使用。',28)
card(50,1400,1400,145,'#e0eeea');tx(77,1419,'169国で数値需要を満たす候補　｜　8国のみ残不足',37,'#1f695c',True);tx(77,1481,'農場・設備・量・水・道路・港・権利の実証なし。8国の生活拠点は次工程。',25,'#416d6a')
tx(55,1576,'9,912合成物理チェック＋1,611経路形状の独立照合',25,'#415f6b')
im.save(P/'LIVS-production-conditions.png')
# map actual 1500x3000 equal-area projection using current W108 ownership; path segments measured, no sites invented
im,d,tx,card=cv(1240,'LIVS｜物流経路の幾何検証','TARGET共有貨物ケース：既存W108/Hstrict地図・陸147辺・海85辺')
arr=np.load(B/'livs-history-society-r05/geo-source/territory.npz');f=np.load(B/'livs-modern-geography-r01/Hstrict-exact-geography.npz')
own=arr['territorial_index_candidate'];land=f['land'].astype(bool);sea=f['sea'].astype(bool)
pal=np.zeros((65536,3),np.uint8);pal[:]=[184,174,148]
g={x['country_id']:x for x in csv.DictReader((B/'livs-region-seat-site-r01/177-region-ledger.tsv').open(),delimiter='\t')}
colors={'C1':(186,199,166),'C2':(214,185,146),'C3':(193,211,167),'C4':(180,192,217),'C5':(211,183,184),'C6':(227,203,146)}
anchors={}
for l in (P/'anchors.txt').read_text().splitlines():
 i,c,s=l.split();base=colors.get(g[c]['proposed_label'][:2],(190,179,155));offset=(int(i)*13)%21-10;pal[int(i)]=np.clip(np.array(base)+offset,0,255);anchors[c]=int(s)
pic=np.zeros((1500,3000,3),np.uint8);pic[sea]=[41,85,110];pic[~sea&~land]=[87,122,145];pic[land]=pal[own[land]]
mapim=Image.fromarray(pic).resize((1400,700),Image.Resampling.LANCZOS).convert('RGBA');over=Image.new('RGBA',mapim.size);od=ImageDraw.Draw(over)
used={x['edge_id']:x for x in t('trade-edge-capacity-scenarios.tsv') if x['logistics_scenario']=='TARGET_SHARED_FREIGHT' and int(x['used_t'])>0}
def paths(n,seg):
 out=C.defaultdict(list)
 for x in t(n):
  if x['edge_id'] in used and x['segment']==seg:
   u=int(x['cell_id']);out[x['edge_id']].append(((u%3000+.5)*1400/3000,(u//3000+.5)*700/1500))
 return out
def drawline(p,col,w=2):
 part=[]
 for x,y in p:
  if part and abs(part[-1][0]-x)>700:
   if len(part)>1:od.line(part,fill=col,width=w)
   part=[]
  part.append((x,y))
 if len(part)>1:od.line(part,fill=col,width=w)
for k,p in sorted(paths('grade12-sea30-paths.tsv','ocean').items()):drawline(p,(106,229,249,188),2)
for k,p in sorted(paths('grade12-paths.tsv','land').items()):drawline(p,(94,76,47,205),2)
unmet=V['target_remaining_unmet_country_ids']
for c,u in anchors.items():
 x=(u%3000+.5)*1400/3000;y=(u//3000+.5)*700/1500
 if c in unmet:od.ellipse((x-5,y-5,x+5,y+5),fill=(228,70,70,255),outline=(255,244,230,255),width=2)
 else:od.ellipse((x-1.5,y-1.5,x+1.5,y+1.5),fill=(255,255,255,180))
mapim=Image.alpha_composite(mapim,over).convert('RGB');im.paste(mapim,(50,205));tx(60,923,'● 赤　未成立の生活拠点8国',27,'#aa5144',True);tx(550,923,'━ 陸経路',27,'#615439',True);tx(900,923,'━ 海経路（水面形状）',27,'#287d90',True)
card(50,985,1400,180);tx(75,1002,'残不足：38.96万t（8国のみ）／169国は合成条件上の需給充足',34,'#256e62',True)
tx(75,1057,'国境327組のうち12%粗勾配で307組・海30m条件で273組に形状。',26)
tx(75,1108,'道路・港・船の実航行・貿易許可・実生産・運行能力は未成立。',25,'#935143',True)
tx(55,1191,'地図は等面積格子投影。白点は政府所在地の候補座標、実施設ではない。',24,'#496574')
im.save(P/'LIVS-production-logistics-network.png')
