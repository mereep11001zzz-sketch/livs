from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
R=Path(__file__).parent;q=json.loads((R/'results/PAIRED-VERIFICATION.json').read_text())['summary']
im=Image.new('RGB',(1100,690),'#f4f7fa');d=ImageDraw.Draw(im)
F=lambda s,b=False:ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',s)
d.text((32,24),'R15 実native｜3組の交互比較',font=F(31,True),fill='#112539')
d.text((32,76),'同一状態・同一画質。CPUとwall tailを別に読む。',font=F(20),fill='#41576c')
for x,title,k0,k1,l0,l1 in [(32,'固定画角：観測の旧／新','obs-old','obs-new','旧観測','新観測'),(565,'連続画角：direct／auto','continuous-direct','continuous-auto','direct','auto')]:
 y=130;d.rounded_rectangle((x,y,x+500,y+480),18,fill='white',outline='#d9e2eb')
 d.text((x+18,y+14),title,font=F(22,True),fill='#112539')
 items=[('観測CPU ms/tick','cpu_observation_mean_ms_median',.6),('描画CPU ms/frame','cpu_render_mean_ms_median',1.4),('全体CPU ms/tick','cpu_total_mean_ms_median',2.7),('wall p95 ms','wall_p95_ms_median',10.)]
 for i,(label,k,maxv) in enumerate(items):
  yy=y+62+i*95;d.text((x+18,yy),label,font=F(17,True),fill='#314d63')
  for j,(key,col) in enumerate([(k0,'#93a7bc'),(k1,'#087e8b')]):
   v=q[key][k];dy=yy+28+j*24;d.rounded_rectangle((x+18,dy,x+18+min(v/maxv,1)*330,dy+16),5,fill=col)
   d.text((x+365,dy-3),f'{v:.3f}',font=F(15),fill='#112539')
 d.rectangle((x+20,y+445,x+43,y+461),fill='#93a7bc');d.text((x+50,y+438),l0,font=F(16),fill='#112539')
 d.rectangle((x+190,y+445,x+213,y+461),fill='#087e8b');d.text((x+220,y+438),l1,font=F(16),fill='#112539')
d.text((33,640),'CPUは改善。観測のwall p95は悪化したため、実ゲームFPSは未合格。',font=F(20),fill='#ac5b28')
im.save(R/'actual-comparison.png')
