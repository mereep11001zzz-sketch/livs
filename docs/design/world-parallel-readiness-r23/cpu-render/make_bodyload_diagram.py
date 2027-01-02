#!/usr/bin/env python3
from pathlib import Path
import csv,json,sys,math
from PIL import Image,ImageDraw,ImageFont
C=Path(sys.argv[1]);O=Path(sys.argv[2])
def F(s,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',s,index=0)
im=Image.new('RGB',(1640,1160),'#15222c');d=ImageDraw.Draw(im)
def tx(x,y,s,size=20,col='#d5e0eb',b=False):d.text((x,y),s,font=F(size,b),fill=col)
tx(22,14,'R23 ｜ 同じ物を支えても、身体の負担・到達・結果は異なる',35,'white',True)
tx(26,70,'実シミュレーションの足・肩・手先の代理点、梁の寸法、支持反力、脚と下限ストッパーの反力。人体の骨格表現ではない。',19)
tx(26,106,'青緑／橙＝左右の代理。上：記録された足の移動（太）と手先（細）。下：実際の最終CPU描画。',18)
cases=[('general-open23','標準：支持できる'),('general-blocked23','障害物：経路を変える'),('weak-body23','負担過大：支持中でも不合格'),('wide-reach23','幅増大：手が届かない')]
for i,(n,title) in enumerate(cases):
 x=16+i*408;y=145;w=396;h=968;P=C/(sys.argv[3]+n[:-2] if len(sys.argv)>3 else n)
 r=list(csv.DictReader((P/'render-ledger.tsv').open(),delimiter='\t'));q=[list(float(row[f'state{k}'])for k in range(64))for row in r];a=q[-1]
 pf=sorted(P.glob('plan-*.json'));plan=json.loads(pf[0].read_text())if pf else {'paths':[[],[]],'rc':-1}
 d.rounded_rectangle((x,y,x+w,y+h),radius=12,fill='#20323f',outline='#536978',width=1)
 tx(x+10,y+12,title,20,'white',True)
 X0=x+10;Y0=y+53;W=w-20;H=290;d.rectangle((X0,Y0,X0+W,Y0+H),fill='#283a45',outline='#536978')
 def pt(px,pz):return X0+W/2+(px-.7)*115,Y0+H/2-(pz+.45)*115
 for z in [-1,-.5,0]:
  p=pt(-.8,z);d.line((p,pt(2.1,z)),fill='#465a67',width=1);tx(p[0]+3,p[1],f'{z:.1f}m',10)
 for l in (P/'fixture.txt').read_text().splitlines():
  z=l.split()
  if z and z[0]=='R':
   b=[float(v)/1000 for v in z[1:]];p1,p2=pt(*b[:2]),pt(*b[2:]);d.rectangle((min(p1[0],p2[0]),min(p1[1],p2[1]),max(p1[0],p2[0]),max(p1[1],p2[1])),fill='#8190a0')
 xx=[a[34]+(u-a[34])*math.cos(a[2])for u in (0,a[40])];p1,p2=pt(xx[0],-a[41]),pt(xx[1],a[41]);d.rectangle((min(p1[0],p2[0]),min(p1[1],p2[1]),max(p1[0],p2[0]),max(p1[1],p2[1])),fill='#e0e8ed')
 for j,color,idx in [(0,'#71d4c1',16),(1,'#f2b75d',25)]:
  p=[pt(v[0]/1000,v[1]/1000)for v in plan['paths'][j]]
  for k in range(0,len(p)-1,2):d.line((p[k],p[k+1]),fill='#eee',width=2)
  fp=[pt(v[idx],v[idx+1])for v in q];hp=[pt(v[idx+2],v[idx+4])for v in q]
  d.line(fp,fill=color,width=4);d.line(hp,fill=color,width=1)
  for xy,rad in [(fp[-1],.15),(hp[-1],.035)]:
   rr=115*rad;d.ellipse((xy[0]-rr,xy[1]-rr,xy[0]+rr,xy[1]+rr),outline=color,width=2)
  tx(fp[0][0]-7,fp[0][1]+17,'始',11,color,True)
 frame=Image.open(P/'render-last.ppm').convert('RGB');frame.thumbnail((w-20,240));im.paste(frame,(x+10,y+355))
 last=json.load(open(P/'task-stats.json'));out=last['sessions'][-1]['group'][7] if last.get('sessions') else 0
 tx(x+10,y+600,f'梁 {a[40]:.2f}m × {2*a[41]:.2f}m / {a[42]:.0f}N',18)
 tx(x+10,y+638,f'手支持：左 {a[5]:.1f} / 右 {a[6]:.1f}N',18)
 tx(x+10,y+674,f'床（脚）：{a[45]:.1f} / {a[55]:.1f}N',18)
 tx(x+10,y+710,f'下限反力：{a[46]:.1f} / {a[56]:.1f}N',18)
 tx(x+10,y+746,f'身体の沈み：{1000*a[43]:.1f} / {1000*a[53]:.1f}mm',18)
 tx(x+10,y+782,f'台の反力：{a[7]+a[8]:.1f}N',18)
 tx(x+10,y+820,f'身体成立：{"成立" if a[63] else "未成立"}',20,'#a6ebcc' if a[63] else '#eaa49a',True)
 tx(x+10,y+858,f'共同結果：{out or "なし"}',21,'#a6ebcc' if out else '#eaa49a',True)
 tx(x+10,y+907,'幾何・反力・合意は独立に判定',14)
tx(22,1130,'※ CPU診断図、全3D・人体・製品FPSではない。図の色や矢印は反力台帳の表示、権限の証明ではない。',16)
im.save(O)
