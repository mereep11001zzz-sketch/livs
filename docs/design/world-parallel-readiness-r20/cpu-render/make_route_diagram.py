#!/usr/bin/env python3
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import csv,json,sys,math
C=Path(sys.argv[1]);O=Path(sys.argv[2]);E=C/'evidence'
def font(s,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',s,index=0)
im=Image.new('RGB',(1320,760),'#13202b');d=ImageDraw.Draw(im)
d.text((25,15),'R20 ｜ 2人の移動を同じ物理座標で確認',font=font(34,True),fill='white')
d.text((25,62),'平面図：実コミットのカプセル中心軌跡、表示用の線。移動命令の追加ではない。',font=font(18),fill='#cad7e5')
for i,(n,label) in enumerate([('A-auto-cross20','自律ローカル回避'),('A-cross-control20','対照：制御なし')]):
 rows=list(csv.DictReader((E/n/'render-ledger.tsv').open(),delimiter='\t'));trace=[json.loads(l) for l in (E/n/'trace.jsonl').read_text().splitlines()]
 x0=24+i*650;y0=106;W=620;H=468
 d.text((x0,y0),label,font=font(24,True),fill='white');d.rectangle((x0,y0+42,x0+W,y0+42+H),fill='#203440',outline='#536b79')
 # Same x/z scale across both. Floor local extent -1500..5000 x, -2000..2500 z; zoom view on crossing lane -1400..1400.
 def pt(x,z):return x0+W/2+x*.19,y0+42+H/2-(z-1450)*.19
 for gx in range(-1000,1001,500):
  a=pt(gx,350);b=pt(gx,2550);d.line((a,b),fill='#3e5360',width=1);d.text((a[0]-18,a[1]-17),str(gx),font=font(11),fill='#a4b5c4')
 for gz in range(500,2501,500):
  a=pt(-1400,gz);b=pt(1400,gz);d.line((a,b),fill='#3e5360',width=1);d.text((a[0]-15,a[1]-10),str(gz),font=font(11),fill='#a4b5c4')
 for j,c,lab in [(2,'#78d4c2','Aya'),(5,'#e8b059','Ren')]:
  p=[pt(float(q[f'body{j}_x_mm']),float(q[f'body{j}_z_mm'])) for q in rows];d.line(p,fill=c,width=4)
  for xy,m in [(p[0],'始'),(p[-1],'終')]:
   r=150*.19;d.ellipse((xy[0]-r,xy[1]-r,xy[0]+r,xy[1]+r),outline=c,width=2);d.text((xy[0]-18,xy[1]-r-23 if j==2 else xy[1]+r+3),lab+' '+m,font=font(12,True),fill=c)
 gaps=[math.hypot(float(q['body2_x_mm'])-float(q['body5_x_mm']),float(q['body2_z_mm'])-float(q['body5_z_mm'])) for q in rows]
 d.text((x0,y0+42+H+12),f'最小中心間隔 {min(gaps):.1f} mm ｜ {len(rows)-1} 物理tick',font=font(19),fill='#cad7e5')
 modes={m:sum(x.get('autonomous_mode')==m for x in trace) for m in (1,2)}
 d.text((x0,y0+42+H+43),f'回避mode1 {modes[1]} / 再開mode2 {modes[2]}',font=font(17),fill='#a6ebcc')
d.text((25,710),'円は半径150mmの説明用。経路判定の実装・合否は、独立物理とD台帳で確認する。',font=font(17),fill='#cad7e5')
im.save(O)
