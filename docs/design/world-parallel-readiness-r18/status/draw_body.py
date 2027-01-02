from pathlib import Path
import json, numpy as np
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parent
r=json.load(open(P.parent/'body/R18-strict-480.json'))
im=Image.new('RGB',(1200,1250),'#101b2c');d=ImageDraw.Draw(im)
def f(n,b=False): return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',n,index=0)
def tx(x,y,s,n=26,c='#edf3ff',b=False):d.text((x,y),s,font=f(n,b),fill=c)
tx(42,30,'R18 身体｜腕・掌の質量と反力',43,b=True);tx(45,92,'13自由度の縮約モデル、実際の計算値から作図',27,'#bdd0e7')
panels=[(0,-1,'腰を上げ、腕を動かす'),(5,240,'机に掌を置き、荷重を支える'),(7,-1,'掌を離し、姿勢を保持する')]
for i,(ph,k,title) in enumerate(panels):
 y=160+335*i;d.rounded_rectangle((42,y,1158,y+310),18,fill='#182d43',outline='#4a6280',width=2)
 h=r['phases'][ph]['history'][k];q=np.array(h['q']);hip=q[:3];sh=hip+np.array([0,.34,.18]);a,b=q[9:11]
 el=sh+.18*np.array([np.sin(a),-np.cos(a),0]);wr=el+.18*np.array([np.sin(a+b),-np.cos(a+b),0]);hand=np.array(h['hand_center_m']);foot=q[3:6]
 scale=215;def_origin=(145,y+272)
 def pt(v):return (def_origin[0]+(v[0]-.3)*scale,def_origin[1]-v[1]*scale)
 # Only measured model coordinates, no anatomical likeness.
 d.line((95,y+272,485,y+272),fill='#a3bbce',width=3)
 d.line((pt([.77,.7,0])[0],pt([.77,.7,0])[1],465,pt([.77,.7,0])[1]),fill='#e6bb67',width=10)
 d.line([pt(foot),pt(hip),pt(sh)],fill='#6ca9d8',width=15,joint='curve')
 d.line([pt(sh),pt(el),pt(wr),pt(hand)],fill='#a6d4fa',width=12,joint='curve')
 for p in [hip,sh,el,wr,hand]:
  x,z=pt(p);d.ellipse((x-7,z-7,x+7,z+7),fill='#f2f7ff')
 x,z=pt(hand);d.rectangle((x-12,z-7,x+12,z+7),fill='#81cba0')
 tx(525,y+20,title,29,b=True)
 ff=h['normal_force_N']
 tx(525,y+78,f'掌反力  {ff[2]:.3f} N',35,'#81cba0',True)
 tx(525,y+137,f'足の反力  {ff[0]:.3f} / {ff[1]:.3f} N',26,'#c7dbef')
 tx(525,y+190,f'掌中心高さ  {hand[1]:.3f} m',26,'#c7dbef')
 tx(525,y+237,'接触は実物理の拘束に従う',25,'#f3cf9b')
tx(46,1190,'身体座標の模式投影・机は上面高さのみ。実人体や手指の形状ではない。',22,'#c6daf1')
im.save(P/'R18-body-illustrated.png')
