from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np,csv,math
P=Path(__file__).resolve().parent
def font(n,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',n,index=0)
def fig(H,title,sub):
 im=Image.new('RGB',(1080,H),'#0d1926');d=ImageDraw.Draw(im)
 def txt(x,y,s,sz=27,color='#eaf3ff',b=False):d.text((x,y),s,font=font(sz,b),fill=color)
 def box(xy,c='#192b3b'):d.rounded_rectangle(xy,18,fill=c)
 txt(40,30,'LIVS  /  WORLD HISTORY R05',24,'#64debf',True);txt(40,76,title,40,b=True);txt(40,135,sub,26,'#a5bbd1');return im,d,txt,box
r=list(csv.DictReader(open(P/'geo-32-unresolved.tsv'),delimiter='\t'))
im,d,txt,box=fig(1500,'未確定32か国の実格子照合','固定W108：1500 × 3000 等面積格子')
box((35,190,1045,380))
for x,n,s,c in [(70,'27','島嶼のみ','#64debf'),(415,'4','大陸陸塊上','#f2c273'),(755,'1','本体＋島','#e4b0ee')]:
 txt(x,206,n,64,c,True);txt(x,300,s,29,c,True)
f=np.load(P/'geo-source/territory.npz');A=f['territorial_index_candidate'];L=f['physical_land_candidate']
rgb=np.zeros((*A.shape,3),dtype=np.uint8);rgb[:]=[18,41,63];rgb[L]=[104,126,137]
cols={'島嶼のみ':(100,222,191),'大陸陸塊上':(242,194,115),'本体と島嶼':(228,176,238)}
for row in r:rgb[A==int(row['stable_grid_index'])]=cols[row['physical_class']]
# actual equal-area W108 raster, no geometry invented.
mp=Image.fromarray(rgb).resize((1000,500),Image.Resampling.NEAREST);im.paste(mp,(40,406))
for row in r:
 lon=float(row['centroid_lon_deg']);lat=math.radians(float(row['centroid_lat_deg']));x=40+(lon+180)/360*1000;y=406+(1-math.sin(lat))/2*500
 col=cols[row['physical_class']]
 d.ellipse((x-4,y-4,x+4,y+4),fill=col,outline='#0a1623',width=1)
txt(50,916,'点は国域の代表位置。候補国域は原本の格子色で表示。',24,'#a5bbd1')
box((35,965,1045,1437));txt(60,986,'同じ陸塊 ≠ 同じ国・政治的所属',33,b=True)
txt(60,1049,'P011・P012：836セルの島を分有',30,'#64debf',True);txt(60,1099,'候補の国域境界29辺。通行・国交は未確認。',25)
txt(60,1162,'C1とC2：一続きの陸塊',30,'#f2c273',True);txt(60,1212,'世界の設計上は別大陸。所属を変更しない。',25)
txt(60,1275,'RF02 50国とC2 47国の差：島嶼3国',29,'#e4b0ee',True);txt(60,1324,'P111・P112・P126。地域フォーラムは別の属性。',25)
txt(45,1465,'32国とも政治大陸所属欄は未変更。地理・国域候補の照合。',22,'#a5bbd1')
im.save(P/'LIVS-geography-32-audit.png')
im,d,txt,box=fig(1400,'全177か国に個別歴史草案','歴史・制度・文化の初期個別案が揃った')
box((35,190,1045,425));txt(65,213,'152 ＋ 25 ＝ 177 / 177',55,'#64debf',True);txt(65,293,'既存152国を保持し、最後の島嶼25国を追加',29);txt(65,345,'確定史・法令・実装の完成率ではない',27,'#f2c273')
box((35,455,1045,825));txt(65,478,'同じ島でも別の国・制度を持つ',32,b=True)
txt(65,540,'P011  ラヴェリエ',29,'#64debf',True);txt(65,583,'選任行政・地方自治',26);txt(65,625,'二市の学びと料理展',28,'#f2c273')
txt(570,540,'P012  コスタリノ',29,'#64debf',True);txt(570,583,'評議会制・中央集権',26);txt(570,625,'二市の色と味の会',28,'#f2c273')
d.line((538,520,538,696),fill='#49677a',width=3)
txt(65,724,'共有陸塊の事実と歴史的な交流の仮説を分離。',25)
box((35,855,1045,1325));txt(65,875,'残すべき未決事項',32,b=True)
for i,(a,b) in enumerate([('531件','国別歴史候補（世界史を加えると626件）'),('175国','言語名候補（マレヴァ・イルサーヴァは未決）'),('32国','物理地理を照合。大陸/政治所属は未変更'),('次工程','建国年代・法令・文化・国際関係の統合監査')]):
 y=947+79*i;txt(65,y,a,32,'#64debf',True);txt(295,y+5,b,25)
txt(45,1362,'1年365日・1世界日3時間05分を維持。',25,'#a5bbd1')
im.save(P/'LIVS-177-history-complete-drafts.png')
