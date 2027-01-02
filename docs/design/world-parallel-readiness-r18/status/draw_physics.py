from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import csv
P=Path(__file__).resolve().parent
rows={(int(r['tick']),int(r['body'])):r for r in csv.DictReader((P.parent/'cpu-physics/results/controls.csv').open()) if r['case']=='two_actions' and r['phase']=='continuous'}
im=Image.new('RGB',(1200,1590),'#101b2c');d=ImageDraw.Draw(im)
def f(n,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',n,index=0)
def text(x,y,s,n=27,c='#e8effa',b=False):d.text((x,y),s,font=f(n,b),fill=c)
def box(x,y,w,h,fill='#152a41',stroke='#435c76'):d.rounded_rectangle((x,y,x+w,y+h),18,fill=fill,outline=stroke,width=2)
text(42,28,'R18｜生活用品の連続物理',45,b=True);text(44,96,'CPU実測・同一簡易身体／箱A・箱B（平面図）',28,'#b5c9e0')
colors=['#6da9e8','#eab95d','#83c79a']
for i,s in enumerate(['簡易リヴ','箱A','箱B']):
 x=65+i*310;d.rounded_rectangle((x,146,x+36,182),8,fill=colors[i]);text(x+49,145,s,27)
panels=[(0,'① 初期配置','A/Bは別物体。Bに入力なし。'),(270,'② Aの作用がBに伝わる','Bは約768mm移動。身体－B直接接触は0。'),(450,'③ Aの横を通りBへ移動','Bの実際の開始座標を保持。'),(700,'④ Bを直接動かした後','Bがさらに約865mm移動、Aは不変。')]
scale=.295
for j,(t,title,sub) in enumerate(panels):
 y=210+j*315;box(45,y,1110,294)
 text(68,y+12,title,30,b=True);text(68,y+54,sub,24,'#c7d7ef')
 # world x [-1250,2200], z [300,2240]
 def pt(x,z):return 460+x*scale, y+102+(z-300)*.090
 # physical shapes diam same scaled uniformly locally on x, y compressed in maps for height
 for b in [1,2,0]:
  r=rows[t,b];x,z=pt(float(r['x_mm']),float(r['z_mm']));rx=(150 if b==0 else 250)*scale;rz=(150 if b==0 else 250)*.090
  if b==0:d.ellipse((x-rx,z-rz,x+rx,z+rz),fill=colors[b],outline='white',width=2)
  else:d.rectangle((x-rx,z-rz,x+rx,z+rz),fill=colors[b],outline='white',width=2)
  text(x-12,z-15,'L' if b==0 else ('A' if b==1 else 'B'),22,'#111d26',True)
 # labelled x scale
 d.line((95,y+272,95+500*scale,y+272),fill='#8ca4c0',width=2)
 text(95,y+243,'横500mm',20,'#a8bed5')
 text(824,y+16,f'tick {t} | {t/60:.2f}秒',23,'#b4c7df')
text(45,1484,'物理の結果だけでは予約・行為完遂の証明にならない。',26,'#ffd799',True)
text(45,1522,'図は実測位置の投影。縦横縮尺は異なる。人体モデルではない。',22,'#9eb3cc')
im.save(P/'R18-physical-contact.png')
