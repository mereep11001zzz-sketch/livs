from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import math
P=Path(__file__).resolve().parent
F=lambda n:ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',n)
N='#173846';T='#078583';O='#ca7035';G='#657c85';B='#eee1c9'
im=Image.new('RGB',(1500,1000),'#f5f7f7');d=ImageDraw.Draw(im)
d.text((35,25),'LIVS｜膝・足関節の運動分離（概念図）',font=F(36),fill=N)
d.text((35,80),'膝蓋骨・距骨・踵骨を独立構造にする。図の角度・移動量は人体実測ではない。',font=F(23),fill=G)
def bone(a,b,w=38,c=B):
 d.line([a,b],fill=N,width=w+4);d.line([a,b],fill=c,width=w)
def ellipse(c,w,h,co=B):
 x,y=c;d.ellipse((x-w/2,y-h/2,x+w/2,y+h/2),fill=co,outline=N,width=2)
def arrow(a,b,col=O,w=5):
 x,y=a;X,Y=b;t=math.atan2(Y-y,X-x);s=15
 d.line([a,b],fill=col,width=w);d.polygon([(X,Y),(X-s*math.cos(t-.55),Y-s*math.sin(t-.55)),(X-s*math.cos(t+.55),Y-s*math.sin(t+.55))],fill=col)
# knee side: anterior left. Upper bone and patella (schematic contact), tibia variable.
for i,(label,angle) in enumerate([('伸展',0),('中間屈曲',40),('深い屈曲',83)]):
 x=55+i*480;y=145
 d.text((x,y),label,font=F(25),fill=N)
 d.rounded_rectangle((x,y+45,x+420,y+430),12,fill='white',outline='#d2e0e4',width=2)
 cx=x+205;cy=y+208
 bone((cx-5,y+72),(cx,cy-23),46);ellipse((cx,cy-14),90,73)
 # separate patellar contact over anterior groove, lower as flexion increases
 px=cx-48+angle*.19;py=cy-10+angle*.46
 ellipse((px,py),33,48,'#f5eedf')
 a=math.radians(angle);start=(cx+angle*.16,cy+29)
 end=(start[0]+143*math.sin(a),start[1]+143*math.cos(a))
 bone(start,end,35);ellipse(start,63,30)
 d.line([(px,py+23),start],fill=T,width=4)
 if i>0:arrow((cx+71,cy+114),(cx+100,cy+70),O)
 d.text((x+14,y+399),'前 ←　橙：回転・随伴移動の例',font=F(16),fill=G)
d.text((35,595),'膝：大腿骨と脛骨の接面・膝蓋骨の滑走を追跡。固定ヒンジ一軸だけで膝を代替しない。',font=F(22),fill=N)
# two-part ankle side with talus and calcaneus, forefoot.
for i,title in enumerate(['距腿関節：背屈・底屈','距骨下関節：内外反などの3D連動']):
 x=55+i*730;y=658
 d.text((x,y),title,font=F(24),fill=N)
 cx=x+224;cy=y+160
 bone((cx-17,y+58),(cx-10,cy-35),43);ellipse((cx,cy-27),80,45)
 ellipse((cx,cy+7),80,48, '#91bfc5');ellipse((cx+25,cy+38),105,46,B)
 bone((cx+18,cy+36),(cx-110,cy+63),24);bone((cx-110,cy+63),(cx-156,cy+64),16)
 if i==0:arrow((cx-73,cy-28),(cx-55,cy+19),O)
 else:arrow((cx+61,cy+20),(cx+65,cy+65),O);arrow((cx-29,cy+39),(cx-56,cy+60),T)
 d.text((cx+85,cy-4),'距骨',font=F(19),fill=T);d.text((cx+93,cy+38),'踵骨',font=F(19),fill=N)
d.text((35,942),'合格：足関節と距骨下関節の動き、足部アーチ、足底接触、膝・股・骨盤の状態が矛盾しない。',font=F(22),fill=T)
im.save(P/'knee-ankle-motion-map.png')
