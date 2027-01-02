#!/usr/bin/env python3
from pathlib import Path
import csv,json,sys,math
from PIL import Image,ImageDraw,ImageFont
C=Path(sys.argv[1]);O=Path(sys.argv[2]);E=C/'evidence'
def F(s,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',s,index=0)
im=Image.new('RGB',(1500,1180),'#13202b');d=ImageDraw.Draw(im)
def tx(x,y,s,size=20,col='#cad7e5',b=False):d.text((x,y),s,font=F(size,b),fill=col)
tx(24,18,'R22 ｜ 支持点まで「実際に到達できるか」を確認',34,'white',True)
tx(25,66,'同じ梁・同じ荷重120N。障害物、観測できる経路、手先代理の位置、支持結果を分けて表示。',20)
tx(25,98,'青緑／橙：左右の足位置（太線）・手先位置（細線）／灰：障害物の平面形状／点線：計画',17)
cases=[('heldout-open22','開放：両者が到達'),('heldout-blocked22','障害物：代替経路で到達'),('heldout-hidden22','未観測：無理に進まず保留')]
for i,(n,title) in enumerate(cases):
 x=22+i*492;y=145;w=470;h=1010;P=E/n
 r=list(csv.DictReader((P/'render-ledger.tsv').open(),delimiter='\t'));q=[list(float(row[f'state{k}'])for k in range(40))for row in r];a=q[-1];plan=json.load(open(P/'plan-22001.json'))
 d.rounded_rectangle((x,y,x+w,y+h),radius=12,fill='#1b2d3a',outline='#4b6576',width=1)
 tx(x+12,y+10,title,23,'white',True)
 # Identical plan scale, actual committed positions in meters.
 X0=x+10;Y0=y+55;W=w-20;H=380;d.rectangle((X0,Y0,X0+W,Y0+H),fill='#21343f',outline='#4b6576')
 def pt(px,pz):return X0+W/2+px*145-.5*145,Y0+H/2-(pz+.45)*145
 for z in [-1,-.5,0]:
  p=pt(-.9,z);d.line((p,pt(1.9,z)),fill='#435866',width=1);tx(p[0]+2,p[1],f'{z:.1f}m',11)
 for u in [-.5,0,.5,1,1.5]:
  p=pt(u,-1.1);d.line((p,pt(u,.3)),fill='#435866',width=1);tx(p[0],p[1]+2,f'{u:.1f}m',11)
 for line in (P/'fixture.txt').read_text().splitlines():
  z=line.split()
  if z and z[0]=='R':
   b=list(map(lambda v:float(v)/1000,z[1:]));p1=pt(b[0],b[1]);p2=pt(b[2],b[3]);d.rectangle((min(p1[0],p2[0]),min(p1[1],p2[1]),max(p1[0],p2[0]),max(p1[1],p2[1])),fill='#788596')
 # Beam projection and planned path vs actual path, no invented trajectory.
 xx=[a[34]+(u-a[34])*math.cos(a[2])for u in (0,1)];d.line((pt(xx[0],0),pt(xx[1],0)),fill='#e2e6eb',width=5)
 for j,color,idx in [(0,'#71d4c1',16),(1,'#f2b75d',25)]:
  path=plan['paths'][j]
  if path:
   p=[pt(v[0]/1000,v[1]/1000)for v in path]
   for k in range(len(p)-1):
    if k%2==0:d.line((p[k],p[k+1]),fill='#f8f4e9',width=2)
  fp=[pt(v[idx],v[idx+1])for v in q];hp=[pt(v[idx+2],v[idx+4])for v in q]
  d.line(fp,fill=color,width=4);d.line(hp,fill=color,width=1)
  for xy,rad in [(fp[-1],.15),(hp[-1],.035)]:
   rr=145*rad;d.ellipse((xy[0]-rr,xy[1]-rr,xy[0]+rr,xy[1]+rr),outline=color,width=2)
  tx(fp[0][0]-8,fp[0][1]+17,'始',12,color,True)
 # Exact native terminal image, cropped side+plan as a single diagnostic.
 frame=Image.open(P/'render-last.ppm').convert('RGB');frame.thumbnail((w-24,300));im.paste(frame,(x+12,y+455))
 last=json.load(open(P/'task-stats.json'));out=last['sessions'][-1]['group'][7] if last.get('sessions') else 0
 tx(x+12,y+750,f'経路判断 rc={plan["rc"]}　候補 {plan["choice"]}',19,'#a6ebcc' if not plan['rc'] else '#e6a09a',True)
 tx(x+12,y+789,f'重心 {a[1]:.3f}m　傾き {math.degrees(a[2]):+.2f}°',18)
 tx(x+12,y+823,f'反力 左{a[5]:.1f}N / 右{a[6]:.1f}N',18)
 tx(x+12,y+858,f'ベンチ {a[7]+a[8]:.1f}N',18)
 tx(x+12,y+895,f'共同結果 {out or "なし"}',21,'#a6ebcc' if out else '#e6a09a',True)
 tx(x+12,y+944,'実代理点と物理台帳。人体の腕・手指ではない。',15)
txt='※ 平面図の円は実proxy半径。手先・足の軌跡はコミット座標、計画は計画台帳。画像から権限や結果を推定しない。'
tx(24,1155,txt,16)
im.save(O)
