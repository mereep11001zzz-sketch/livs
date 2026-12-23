from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
p=Path(__file__).resolve().parent
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
F=lambda n:ImageFont.truetype(font,n)
bg='#f5f7f7'; n='#163543'; g='#657a86'; a='#078b85'; b='#ce743a'; c='#715b9a'
im=Image.new('RGB',(1560,1000),bg);d=ImageDraw.Draw(im)
d.text((38,26),'LIVS｜頭部断面の位置指定（技術図・採用前）',font=F(36),fill=n)
d.text((38,76),'実際の3Dに対して共通の身体座標を用い、断面ごとに位置をmmで記録する。',font=F(22),fill=g)
# symbolic heads viewed from front, side and superior
def front(x,y):
 d.ellipse((x+95,y,x+355,y+355),outline=n,width=4,fill='#eee5da')
 d.ellipse((x+66,y+145,x+115,y+225),outline=n,width=3,fill='#eee5da')
 d.ellipse((x+336,y+145,x+385,y+225),outline=n,width=3,fill='#eee5da')
 d.ellipse((x+156,y+128,x+202,y+155),outline=g,width=3)
 d.ellipse((x+249,y+128,x+295,y+155),outline=g,width=3)
 d.line([(x+225,y+154),(x+215,y+204),(x+238,y+204)],fill=g,width=3)
 d.line((x+185,y+250,x+265,y+250),fill=g,width=3)
 d.line((x+225,y-25,x+225,y+390),fill=a,width=5)
 d.line((x+40,y+144,x+410,y+144),fill=b,width=5)
 d.text((x+235,y-28),'S0',font=F(24),fill=a)
 d.text((x+402,y+100),'A1',font=F(24),fill=b)
def side(x,y):
 q=[(x+190,y+5),(x+300,y+18),(x+355,y+90),(x+345,y+190),(x+303,y+270),(x+260,y+310),(x+160,y+350),(x+105,y+315),(x+105,y+260),(x+80,y+238),(x+105,y+218),(x+62,y+203),(x+105,y+165),(x+105,y+98),(x+140,y+35)]
 d.polygon(q,fill='#eee5da',outline=n,width=4)
 d.ellipse((x+245,y+140,x+285,y+215),outline=g,width=3)
 d.line((x+155,y-25,x+155,y+390),fill=c,width=5)
 d.line((x+40,y+144,x+410,y+144),fill=b,width=5)
 d.text((x+165,y-28),'C1',font=F(24),fill=c);d.text((x+402,y+100),'A1',font=F(24),fill=b)
def top(x,y):
 d.ellipse((x+100,y,x+350,y+355),outline=n,width=4,fill='#eee5da')
 d.polygon([(x+190,y+15),(x+225,y-15),(x+260,y+15)],fill='#eee5da',outline=n,width=3)
 d.line((x+225,y-25,x+225,y+390),fill=a,width=5)
 d.line((x+70,y+110,x+380,y+110),fill=c,width=5)
 d.line((x+310,y-10,x+310,y+365),fill=a,width=3)
 d.text((x+235,y-28),'S0',font=F(24),fill=a);d.text((x+320,y+325),'S-R',font=F(24),fill=a);d.text((x+380,y+73),'C1',font=F(24),fill=c)
for i,(lbl,fn) in enumerate([('正面',front),('本人左側面（前は左）',side),('頭頂から（前は上）',top)]):
 x=35+i*510;d.text((x+45,135),lbl,font=F(24),fill=n);fn(x,200)
rows=[(a,'S0 / 正中矢状','X=0の断面。鼻中隔・口蓋・舌など。眼球、耳、左右鼻甲介は正中面にない。'),
      (a,'S-L/R / 傍矢状','Xを個体の左／右へ移す。眼窩・鼻甲介・顎関節・耳は別々の面で確認。'),
      (c,'C1 / 冠状','Yを各構造の前後位置へ設定。眼球・鼻腔・副鼻腔は同一位置の実断面を使用。'),
      (b,'A1 / 水平','Zを設定。眼球中心、鼻腔、顎関節、歯列等を高さ別に確認。')]
for i,(col,label,desc) in enumerate(rows):
 y=650+i*72;d.rounded_rectangle((35,y,425,y+49),8,fill=col);d.text((50,y+7),label,font=F(22),fill='white');d.text((445,y+8),desc,font=F(22),fill=n)
d.text((35,957),'模式図の線位置は例。有効な断面は同一3D原本から生成し、傾き・オフセット・対象個体の座標を保存。',font=F(20),fill=g)
im.save(p/'section-plane-map.png')
