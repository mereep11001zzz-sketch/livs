#!/usr/bin/env python3
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).parent
D=json.loads((R/'results/heldout-summary.json').read_text())
im=Image.new('RGB',(1160,820),'#f4f7fa');d=ImageDraw.Draw(im)
f='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';b='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
F=lambda s,bold=False:ImageFont.truetype(b if bold else f,s)
d.text((35,25),'R15 CPU描画｜描画準備と同一フレーム再利用',font=F(32,True),fill='#112539')
d.text((35,78),'R14の凍結実姿勢、同一画角・同一画質・3回のCPU中央値',font=F(21),fill='#41576c')
labels=['固定','短期切替','連続移動','材質/照明混合','動的表示材質','連続2描画']
for j,name in enumerate(['A-alt78','B-full-test-room']):
 x=35+j*560;y=140
 d.rounded_rectangle((x,y,x+535,y+555),18,fill='white',outline='#d9e2eb')
 d.text((x+20,y+14),name,font=F(24,True),fill='#112539')
 for i,q in enumerate(D[name]['median_cpu_ms_per_frame']):
  yy=y+65+i*76;d.text((x+20,yy),labels[i],font=F(17),fill='#2e465a')
  for k,(key,col) in enumerate([('r14-auto','#93a7bc'),('auto','#087e8b')]):
   v=q[key];l=min(1.6,v)/1.6*350;dy=yy+27+k*19
   d.rounded_rectangle((x+20,dy,x+20+l,dy+14),5,fill=col)
   d.text((x+385,dy-5),f'{v:.3f}ms',font=F(14),fill='#112539')
  faster=q['auto']<q['r14-auto']
  d.text((x+420,yy+1),'改善' if faster else '低下/同等',font=F(15,True),fill='#26744e' if faster else '#ac5b28')
d.rectangle((40,720,67,738),fill='#93a7bc');d.text((75,713),'R14 auto',font=F(20),fill='#112539')
d.rectangle((220,720,247,738),fill='#087e8b');d.text((255,713),'R15 auto',font=F(20),fill='#112539')
d.text((35,764),'全10,486照合 RGB/深度差0。連続2描画2.00〜2.03倍。単一描画は一部遅化。',font=F(20),fill='#334c60')
im.save(R/'comparison.png')
