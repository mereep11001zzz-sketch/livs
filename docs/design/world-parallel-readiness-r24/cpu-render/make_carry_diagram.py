#!/usr/bin/env python3
from pathlib import Path
import csv,json,sys,math
from PIL import Image,ImageDraw,ImageFont
C=Path(sys.argv[1]);out=Path(sys.argv[2])
def F(s,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',s,index=0)
im=Image.new('RGB',(1640,1120),'#14222b');d=ImageDraw.Draw(im)
def tx(x,y,s,size=20,col='#d5e0eb',b=False):d.text((x,y),s,font=F(size,b),fill=col)
tx(24,14,'R24 ｜ 持ち上げるだけではなく、二人で同じ物を運ぶ',35,'white',True)
tx(26,66,'実物理の梁（長さ・幅）、足・手先の代理、経路、移動と停止を同一時刻で照合。人体の歩行・手指・3Dではない。',19)
tx(26,100,'上：実経路／白枠＝移動前／白い面＝終了時の梁。下：CPU診断の終了画像。色・画像は権限の証明ではない。',18)
cases=[('main24','運搬成立：+0.4m'),('blocked24','観測障害物：運搬保留'),('initial-interrupt24','初回失敗：惰性で目標超過'),('interrupt24','再開：置き直し後に成立')]
for i,(n,title) in enumerate(cases):
 x=16+i*408;y=142;w=396;h=943;P=C/((sys.argv[3] if len(sys.argv)>3 else '')+n)
 r=list(csv.DictReader((P/'render-ledger.tsv').open(),delimiter='\t'));q=[[float(row[f'state{k}'])for k in range(92)]for row in r];a=q[-1]
 d.rounded_rectangle((x,y,x+w,y+h),radius=12,fill='#20323f',outline='#536978',width=1)
 tx(x+10,y+10,title,20,'white',True)
 X0=x+10;Y0=y+51;W=w-20;H=310;d.rectangle((X0,Y0,X0+W,Y0+H),fill='#283a45',outline='#536978')
 def pt(px,pz):return X0+W/2+(px-.88)*98,Y0+H/2-(pz+.35)*98
 for z in (-1,-.5,0,.5):
  p=pt(-.85,z);d.line((p,pt(2.55,z)),fill='#465a67',width=1);tx(p[0]+2,p[1],f'{z:.1f}m',10)
 for l in (P/'fixture.txt').read_text().splitlines():
  s=l.split()
  if s and s[0]=='R':
   b=[float(v)/1000 for v in s[1:]];p1,p2=pt(*b[:2]),pt(*b[2:]);d.rectangle((min(p1[0],p2[0]),min(p1[1],p2[1]),max(p1[0],p2[0]),max(p1[1],p2[1])),fill='#a56b70')
 def beam_box(v):
  p1,p2=pt(v[64],v[65]-v[41]),pt(v[64]+v[40],v[65]+v[41]);return (min(p1[0],p2[0]),min(p1[1],p2[1]),max(p1[0],p2[0]),max(p1[1],p2[1]))
 d.rectangle(beam_box(q[0]),outline='#eee',width=2)
 for v in q[::150]:d.rectangle(beam_box(v),outline='#647e8b',width=1)
 d.rectangle(beam_box(a),fill='#dbe6ed')
 d.line([pt(v[64]+v[34],v[65])for v in q],fill='#f4f4cb',width=3)
 for j,color,idx in [(0,'#71d4c1',16),(1,'#f2b75d',25)]:
  fp=[pt(v[idx],v[idx+1])for v in q];hp=[pt(v[idx+2],v[idx+4])for v in q]
  d.line(fp,fill=color,width=4);d.line(hp,fill=color,width=1)
  for xy,rad in [(fp[-1],.15),(hp[-1],.035)]:
   rr=98*rad;d.ellipse((xy[0]-rr,xy[1]-rr,xy[0]+rr,xy[1]+rr),outline=color,width=2)
  tx(fp[0][0]-7,fp[0][1]+16,'始',10,color,True)
 tx(x+10,y+365,'実際の最終CPU診断',14)
 frame=Image.open(P/'render-last.ppm').convert('RGB');frame.thumbnail((w-20,240));im.paste(frame,(x+10,y+389))
 last=json.load(open(P/'task-stats.json'));session=last['sessions'][-1];outcome=session['group'][6]
 max_speed=max(math.hypot(v[66],v[67])for v in q)
 max_force=max(math.hypot(v[68]+v[70],v[69]+v[71])for v in q)
 tx(x+10,y+635,f'実変位：X {a[64]:+.3f}m / Z {a[65]:+.3f}m',18)
 tx(x+10,y+667,f'最大速度 {max_speed:.3f}m/s',17)
 tx(x+10,y+699,f'水平手力 合計最大 {max_force:.1f}N',17)
 tx(x+10,y+731,f'終端速度 {math.hypot(a[66],a[67]):.4f}m/s',17)
 tx(x+10,y+763,f'終端支持 左 {a[5]:.1f}/右 {a[6]:.1f}N',17)
 tx(x+10,y+795,f'物理衝突フラグ {sum(bool(v[86])for v in q)} tick',17)
 tx(x+10,y+835,f'共同結果：{outcome or "なし"}',22,'#a6ebcc' if outcome else '#eaa49a',True)
 tx(x+10,y+885,'終端の停止・身体・合意を別々に検査',14)
tx(24,1092,'※ 2D診断図のみ。実線はコミットされた代理位置。観測による保留と衝突後停止を同一視しない。',16)
im.save(out)
