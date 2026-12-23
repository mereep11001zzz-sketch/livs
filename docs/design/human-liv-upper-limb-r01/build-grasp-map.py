from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import math
P=Path(__file__).resolve().parent
F=lambda n:ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',n)
N='#173846';T='#058486';O='#cb703e';G='#6d8591';B='#e9ddc5'
im=Image.new('RGB',(1500,1100),'#f5f7f7');d=ImageDraw.Draw(im)
d.text((38,23),'LIVS｜前腕の回旋・親指対立・把持の共通設計',font=F(33),fill=N)
d.text((38,75),'模式図：骨を個別に連結し、手指を物の形・寸法・接触から決める。角度や距離は未採用。',font=F(21),fill=G)
def arrow(a,b,col=T,width=5):
 x1,y1=a;x2,y2=b;d.line([a,b],fill=col,width=width)
 t=math.atan2(y2-y1,x2-x1);s=14
 d.polygon([(x2,y2),(x2-s*math.cos(t-.5),y2-s*math.sin(t-.5)),(x2-s*math.cos(t+.5),y2-s*math.sin(t+.5))],fill=col)
def chain(points,col=B,width=22,marks=True):
 d.line(points,fill=N,width=width+4,joint='curve')
 d.line(points,fill=col,width=width,joint='curve')
 if marks:
  for x,y in points[:-1]:
   d.ellipse((x-7,y-7,x+7,y+7),fill=O,outline='white',width=1)
# Forearm x-ray style schematic; distal radius sweeps around ulna over the rotation.
for i,label in enumerate(['回外（掌上）','中間位','回内（掌下）']):
 x=70+i*480;y=134
 d.text((x,y),label,font=F(25),fill=N)
 d.rounded_rectangle((x,y+48,x+430,y+347),12,fill='white',outline='#d2e0e4',width=2)
 # elbow and ulna: fixed illustration reference
 d.ellipse((x+163,y+73,x+255,y+121),outline=N,fill=B,width=2)
 chain([(x+237,y+115),(x+236,y+320)],width=19,marks=False)
 endx=[x+172,x+217,x+266][i]
 chain([(x+176,y+120),(x+166+(endx-x-172)*.47,y+213),(endx,y+320)],col='#97c8c8',width=17,marks=False)
 for px,py in [(x+237,y+115),(x+176,y+120),(x+236,y+320),(endx,y+320)]:d.ellipse((px-5,py-5,px+5,py+5),fill=O,outline='white',width=1)
 if i==2:arrow((x+172,y+310),(endx,y+322),T)
 d.text((x+263,y+114),'尺骨',font=F(18),fill=N)
 d.text((x+75,y+114),'橈骨',font=F(18),fill=T)
d.text((38,500),'橈骨頭・近位/遠位橈尺関節を連動させ、回内で橈骨が尺骨を横切る。前腕全体をねじるだけでは不可。',font=F(20),fill=N)
# grasp schematic side slices; geometric contact not true anatomical grasp
for i,(label,desc) in enumerate([('親指対立・精密把持','母指と人差し指の接触面'),('円柱の握り','直径・質量・摩擦で姿勢が変化'),('把持限界','届かない物は持ち方・道具を変更')]):
 x=70+i*480;y=567
 d.text((x,y),label,font=F(25),fill=N)
 d.rounded_rectangle((x,y+48,x+430,y+340),12,fill='white',outline='#d2e0e4',width=2)
 cx=x+220;cy=y+205;rr=[23,57,105][i]
 d.ellipse((cx-rr,cy-rr,cx+rr,cy+rr),fill='#dae8ef',outline=N,width=3)
 if i==0:
  # fingertips meet object on opposite sides
  chain([(x+90,y+267),(x+127,y+231),(x+170,y+205),(cx-rr-6,cy)],width=16)
  chain([(x+94,y+280),(x+148,y+292),(x+196,y+266),(cx+rr+6,cy)],width=18)
  for px in [cx-rr,cx+rr]:d.ellipse((px-5,cy-5,px+5,cy+5),fill=T)
 elif i==1:
  chain([(x+110,y+271),(x+113,y+200),(x+150,y+150),(cx,y+137)],width=16)
  chain([(x+105,y+275),(x+168,y+292),(x+235,y+282),(cx+rr+9,y+209)],width=20)
  for px,py in [(cx,cy-rr),(cx+rr,cy)]:d.ellipse((px-5,py-5,px+5,py+5),fill=T)
 else:
  chain([(x+59,y+285),(x+64,y+218),(x+72,y+152),(x+98,y+129)],width=15)
  chain([(x+58,y+287),(x+99,y+309),(x+140,y+317),(x+172,y+320)],width=18)
  d.text((x+270,y+105),'×',font=F(46),fill=O)
 d.text((x,y+353),desc,font=F(20),fill=N)
d.text((35,990),'対象物の接触面・サイズ・重さ・摩擦と、個体の骨長・可動域・力・技能を入力にする。',font=F(21),fill=N)
d.text((35,1040),'合格：指先・掌の接触を保ち、指同士や物体の貫通を防ぐ。届かない時は別の持ち方へ。',font=F(21),fill=T)
im.save(P/'forearm-grasp-map.png')
