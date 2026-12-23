from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import math
P=Path(__file__).resolve().parent
F=lambda n:ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',n)
navy='#173846';teal='#078583';orange='#c26d33';grey='#617b87';bone='#ede0c7';bg='#f5f7f7'
im=Image.new('RGB',(1550,1190),bg);d=ImageDraw.Draw(im)
d.text((35,22),'LIVS｜足底荷重とアーチ・歩行時の接地',font=F(36),fill=navy)
d.text((35,75),'形状・色は説明用、測定圧力ではない。歩容・地形・靴・体格・疲労で接地点と荷重は変わる。',font=F(23),fill=grey)
def arr(a,b,c=teal,w=5):
 x,y=a;X,Y=b;t=math.atan2(Y-y,X-x);s=16
 d.line([a,b],fill=c,width=w);d.polygon([(X,Y),(X-s*math.cos(t-.55),Y-s*math.sin(t-.55)),(X-s*math.cos(t+.55),Y-s*math.sin(t+.55))],fill=c)
# illustrative foot outline (right plantar toes up, medial right), split into pressure zones.
def foot(x,y,active,title):
 # regions are intentionally symbolic, not data
 d.text((x+5,y),title,font=F(24),fill=navy)
 start=y+43
 regions=[('T5',36,67,29,40),('T4',68,47,33,43),('T3',102,39,34,43),('T2',137,32,34,44),('T1',178,23,45,60),('M5',36,111,35,54),('M4',72,104,35,55),('M3',108,101,35,58),('M2',143,101,35,58),('M1',183,103,41,59),('LM',66,175,57,78),('MM',123,174,61,78),('LH',83,277,44,65),('MH',128,277,44,65)]
 for k,xx,yy,w,h in regions:
  cx=x+xx;cy=start+yy;co=teal if k in active else '#e4ebed';ed=navy if k in active else '#afc1c7'
  d.ellipse((cx-w/2,cy-h/2,cx+w/2,cy+h/2),fill=co,outline=ed,width=2)
  if x<100:d.text((cx,cy),k,font=F(13),fill='white' if k in active else navy,anchor='mm')
 # center-of-pressure marker ONLY illustrative
 if title.startswith('踵'):d.ellipse((x+100,start+270,x+112,start+282),fill=orange)
 elif title.startswith('荷重'):d.ellipse((x+104,start+178,x+116,start+190),fill=orange)
 elif title.startswith('蹴'):d.ellipse((x+170,start+90,x+182,start+102),fill=orange)
y=139
foot(55,y,{'LH','MH'},'踵接地（例）')
foot(395,y,{'LH','MH','LM','MM','M1','M2','M3','M4','M5'},'荷重移動（例）')
foot(735,y,{'M1','M2','M3','T1','T2'},'蹴り出し（例）')
foot(1075,y,set(),'遊脚（無接地）')
d.text((35,516),'青緑：接触・荷重候補　橙：重心ではなく足底圧中心の位置例。実際の配分・経路は測定比較で決める。',font=F(22),fill=grey)
# longitudinal arch symbolic load illustration
def arch(x,y,title,low=False):
 d.text((x,y),title,font=F(23),fill=navy)
 d.line((x+5,y+200,x+680,y+200),fill=grey,width=3)
 yy=y+112 if low else y+84
 pts=[(x+55,y+179),(x+155,y+133),(x+290,yy),(x+460,y+140),(x+570,y+179),(x+630,y+180)]
 d.line(pts,fill=navy,width=19,joint='curve');d.line(pts,fill=bone,width=15,joint='curve')
 d.line([(x+55,y+185),(x+570,y+185)],fill=teal,width=5)
 if low:
  arr((x+290,y+38),(x+290,y+108),orange)
  arr((x+50,y+186),(x+50,y+137),teal)
  arr((x+570,y+186),(x+570,y+137),teal)
 else:
  d.line((x+290,y+100,x+290,y+190),fill=orange,width=3)
  d.text((x+310,y+110),'縦アーチ高さ',font=F(19),fill=orange)
 d.text((x+15,y+210),'踵',font=F(18),fill=grey);d.text((x+550,y+210),'前足部',font=F(18),fill=grey)
arch(45,594,'縦アーチ（無負荷の例）')
arch(790,594,'荷重時の変形（例）',True)
d.text((35,857),'横アーチ、足底腱膜、足内在筋と足趾の背屈も連動。縦アーチだけで足の剛性を決めない。',font=F(23),fill=navy)
d.text((35,910),'✓  足底14領域（踵内外・中足部内外・中足骨頭5・各趾5）を個別に管理する。',font=F(24),fill=teal)
d.text((35,959),'✓  各領域の接触面積、法線力、圧力（N/m²）、摩擦・滑りを同時刻で検査する。',font=F(24),fill=teal)
d.text((35,1008),'✓  平地、傾斜、段差、靴、荷物、同一身長の別足型を比較。無接地では足底荷重ゼロ。',font=F(24),fill=teal)
d.text((35,1063),'×  常に同じ足跡・荷重配分、空中に浮いた足、地面への貫通、重心移動に反する支持力は不合格。',font=F(22),fill=orange)
d.text((35,1120),'実圧分布・時刻・アーチの変形量は未決。試験の比較方針を示す図。',font=F(20),fill=grey)
im.save(P/'foot-contact-load-map.png')
