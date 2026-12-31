from pathlib import Path
import csv,json,numpy as np
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parent;B=P.parent
def rows(n):return list(csv.DictReader((P/n).open(encoding='utf8'),delimiter='\t'))
def fn(n,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',n)
im=Image.new('RGB',(1500,1770),'#f0f6f4');d=ImageDraw.Draw(im)
def tx(x,y,s,z=28,c='#163e50',b=False):d.text((x,y),s,font=fn(z,b),fill=c)
def card(x,y,w,h,col='#ffffff'):d.rounded_rectangle((x,y,x+w,y+h),radius=20,fill=col)
d.rectangle((0,0,1500,155),fill='#184b59');tx(42,23,'LIVS｜ミナシロ・南凪諸島',48,'#fff',True);tx(46,91,'採用B｜3島・6小島・12万人　／　国数177のまま',30,'#d4ebe5')
orig=np.load(B/'livs-modern-geography-r01/Hstrict-exact-geography.npz');own0=np.load(B/'livs-history-society-r05/geo-source/territory.npz')['territorial_index_candidate'];geo=np.load(P/'N08-geography-design-r02.npz');own=geo['territory'];z=geo['z'];new=geo['land']&~orig['land'].astype(bool)
reg=rows('island-design.tsv');islet=rows('fine-islets.tsv')
Y0,Y1=348,411;X0,X1=2485,2565
def map_panel(x0,y0,after):
 ss=(slice(Y0,Y1),slice(X0,X1)); l=(geo['land'] if after else orig['land'])[ss].astype(bool);o=(own if after else own0)[ss];zz=(z if after else orig['z'])[ss]
 rgb=np.zeros(l.shape+(3,),np.uint8);rgb[:]=[25,82,113];rgb[(~l)&(zz>-155)]=[52,128,152];rgb[(~l)&(zz>-85)]=[75,158,174];rgb[l]=[197,195,168];rgb[o==8]=[105,171,139]
 if after:rgb[new[ss]]=[230,159,76]
 # approximate projected relation latitude ~29; equal area dx~2.29km dy~1.91km
 ww,hh=660,435
 im.paste(Image.fromarray(rgb).resize((ww,hh),Image.Resampling.NEAREST),(x0,y0))
 def xy(cell):
  y,x=divmod(int(cell),3000);return (x0+(x-X0+.5)*ww/(X1-X0),y0+(y-Y0+.5)*hh/(Y1-Y0))
 for r in reg:
  x,y=xy(r['town_cell']);d.ellipse((x-5,y-5,x+5,y+5),fill='#fff',outline='#19475a',width=2);d.line((x,y,x+15,y-12),fill='white',width=2);tx(x+17,y-23,r['island'],23,'white',True)
 if after:
  for r in islet:
   x,y=xy(r['parent_cell']);d.ellipse((x-3,y-3,x+3,y+3),fill='#fff3b4',outline='#82582c')
 return xy
tx(48,179,'旧地図｜37セル / 161.4 km²',34,b=True);tx(790,179,'採用地図｜69セル / 301.1 km²',34,b=True);map_panel(42,235,False);map_panel(790,235,True)
tx(48,683,'緑：既存ミナシロ　橙：追加32セル　淡青：浅い海の設計　黄：細分小島6',25)
for i,r in enumerate(reg):
 x=40+i*476;card(x,735,460,240);tx(x+19,750,r['island'],35,'#1c6d65',True);tx(x+19,803,f"{float(r['area_km2']):.1f} km²｜{int(r['population']):,}人",28,b=True)
 for j,s in enumerate([['汐庭市・市場・学校・病院','赤瓦の旧市街と港湾'],['綾瀬町・染織・島野菜','石垣の集落と農園'],['珊汐町・工芸・海洋研究','白砂浜・海辺の保全']][i]):tx(x+19,857+j*43,s,25)
# Climate comparison
card(40,1025,910,500);tx(65,1040,'南凪本島｜12か月気候目標',34,b=True);tx(65,1094,'冬も温暖、初夏・晩夏は雨と嵐に備える',23)
c=[r for r in rows('monthly-climate-design.tsv') if r['island']=='南凪本島'];x0,y0=110,1450;dx=67
for i,r in enumerate(c):
 x=x0+i*dx;h=float(r['rain_mm'])/250*205;d.rounded_rectangle((x-17,y0-h,x+17,y0),radius=4,fill='#8bc4ca');tx(x-12,y0+8,str(i+1),21)
pts=[(x0+i*dx,y0-(float(r['air_C'])-10)/22*270) for i,r in enumerate(c)];d.line(pts,fill='#d38946',width=5)
for x,y in pts:d.ellipse((x-5,y-5,x+5,y+5),fill='#d38946')
tx(68,1150,'青：雨量　橙：気温　17.5〜28.5°C',24);tx(68,1491,'年間雨量目標 1,700mm（気候実証前）',23)
card(975,1025,485,500);tx(995,1040,'小島の細分地形',32,b=True)
fine=np.load(P/'fine-islet-geography.npz')
for i,r in enumerate(islet):
 x=995+(i%2)*228;y=1094+(i//2)*135;zz=fine[f'islet_{i+1}_elev'];rgb=np.zeros(zz.shape+(3,),np.uint8);rgb[:]=[30,85,119];rgb[(zz<0)&(zz>-85)]=[58,147,163];rgb[(zz<0)&(zz>-25)]=[121,190,187];rgb[zz>=0]=[216,194,132];rgb[zz>6]=[104,170,135];im.paste(Image.fromarray(rgb).resize((103,103)),(x,y));tx(x+108,y+6,r['name'],20);tx(x+108,y+45,f"{float(r['area_km2']):.2f}km²",19)
card(40,1553,1420,167,'#ddede4');tx(65,1571,'追加は世界開始時の地理改訂。埋立工事ではない。',34,'#236b5f',True);tx(65,1630,'地形・地図・合成流域は設計済み。気候・地質・港湾・生態の実証は別工程。',25)
im.save(P/'LIVS-南凪諸島-R02地図.png')
