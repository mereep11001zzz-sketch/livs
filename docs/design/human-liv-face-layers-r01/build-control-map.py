from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
p=Path(__file__).resolve().parent
f='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
F=lambda n:ImageFont.truetype(f,n)
bg='#f5f7f7';navy='#173846';teal='#00877d';orange='#cb7239';gray='#5f7986';rose='#ce7d75';gold='#d5ab4d'
im=Image.new('RGB',(1450,1170),bg);d=ImageDraw.Draw(im)
d.text((35,20),'LIVS｜顔面の局所制御と支持構造（模式）',font=F(35),fill=navy)
d.text((35,73),'同一個体の骨格・顔立ちは固定し、左右の局所制御を組み合わせる。筋の形と付着位置は未計測。',font=F(23),fill=gray)
# head schematic
d.ellipse((95,167,545,728),fill='#f0dfd0',outline=navy,width=4)
d.ellipse((67,388,125,460),fill='#f0dfd0',outline=navy,width=3)
d.ellipse((515,388,573,460),fill='#f0dfd0',outline=navy,width=3)
d.line((320,150,320,748),fill='#bcc9cc',width=2)
d.text((95,132),'本人右',font=F(20),fill=gray);d.text((470,132),'本人左',font=F(20),fill=gray)
# colored patches represent approximate regions, not muscle anatomy shapes
for x in [207,433]:
 d.rounded_rectangle((x-78,204,x+78,316),18,outline=rose,width=5)
 d.ellipse((x-91,323,x+91,425),outline=rose,width=6)
 d.ellipse((x-49,349,x+49,390),outline=navy,width=3,fill='white')
 d.ellipse((x-10,360,x+10,380),fill=navy)
d.line([(245,426),(300,480)],fill=rose,width=12);d.line([(395,426),(340,480)],fill=rose,width=12)
d.polygon([(300,392),(282,470),(357,470),(340,392)],outline=navy,width=3)
d.ellipse((220,494,420,584),outline=rose,width=7)
d.line((244,540,396,540),fill=navy,width=3)
d.rounded_rectangle((129,432,177,586),12,outline=rose,width=6)
d.rounded_rectangle((463,432,511,586),12,outline=rose,width=6)
d.ellipse((267,594,373,668),outline=rose,width=5)
def arrow(x1,y1,x2,y2,co=teal,w=5):
 import math
 d.line((x1,y1,x2,y2),fill=co,width=w)
 t=math.atan2(y2-y1,x2-x1);s=14
 d.polygon([(x2,y2),(x2-s*math.cos(t-.5),y2-s*math.sin(t-.5)),(x2-s*math.cos(t+.5),y2-s*math.sin(t+.5))],fill=co)
for a in [(210,320,210,271),(430,320,430,271),(231,350,278,361),(409,350,362,361),(210,340,210,378),(430,340,430,378),(249,535,196,487),(391,535,444,487),(270,540,312,540),(370,540,328,540),(320,600,320,570),(150,570,150,511),(490,570,490,511)]:arrow(*a)
# numbers point to nearby regions
for k,x,y in [(1,172,218),(2,312,327),(3,464,365),(4,300,460),(5,177,460),(6,420,536),(7,320,653),(8,476,580)]:
 d.ellipse((x-17,y-17,x+17,y+17),fill=navy);d.text((x,y-1),str(k),font=F(21),fill='white',anchor='mm')
labels=[('1　額・眉','前頭筋：左右・内外側の眉上げ'),('2　眉間','皺眉筋・鼻根：内下方への移動'),('3　まぶた','眼輪筋・挙筋：眼球面に沿う開閉'),('4　鼻・上唇','鼻翼・上唇の局所変位'),('5　頬','頬骨筋：口角の上外方移動'),('6　唇','口輪筋：閉鎖・丸め・突出'),('7　顎先','オトガイ筋・下唇下制筋'),('8　咀嚼','咬筋と顎関節。側頭・翼突筋は深部')]
for i,(a,b) in enumerate(labels):
 y=145+i*75
 d.text((630,y),a,font=F(25),fill=navy)
 d.text((630,y+33),b,font=F(21),fill=gray)
# 4 stage structure pipeline
yy=802
for i,(title,desc,col) in enumerate([('骨格・軟骨','中立の支持と関節',navy),('筋・腱','局所の力・方向',rose),('脂肪・支持','体積・滑り・張り',gold),('皮膚','輪郭・皺・接触',teal)]):
 x=35+i*355;d.rounded_rectangle((x,yy,x+312,yy+145),15,fill='white',outline=col,width=4)
 d.text((x+20,yy+21),title,font=F(26),fill=navy);d.text((x+20,yy+74),desc,font=F(21),fill=gray)
 if i<3:arrow(x+315,yy+72,x+349,yy+72,teal,4)
d.text((35,968),'中立個体差（顔立ち・年齢・脂肪分布）と、その場の表情・視線・発話を別入力として保持。',font=F(23),fill=navy)
d.text((35,1018),'合格：骨の形を変えずに局所運動が連動、眼球・歯・唇の接触を維持し、入力ゼロで中立へ復帰。',font=F(23),fill=teal)
d.text((35,1068),'注意：地域の範囲・矢印は方向の模式であり、筋の正確な形状や起始停止・解剖学上の測定値ではない。',font=F(21),fill=gray)
im.save(p/'facial-control-map.png')
