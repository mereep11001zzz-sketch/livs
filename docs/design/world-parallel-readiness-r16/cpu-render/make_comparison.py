from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,sys
R=Path(__file__).parent;C=Path(sys.argv[1]);q=json.loads((R/'results/PAIRED-VERIFICATION.json').read_text())['summary']
im=Image.new('RGB',(1150,930),'#f4f7fa');d=ImageDraw.Draw(im)
F=lambda n,b=False:ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',n)
d.text((28,22),'R16｜同一リヴ・時計・描画の実証',font=F(31,True),fill='#112539')
d.text((28,73),'実Joltカプセル本人を表示。render回数で世界時刻は変わらない。',font=F(20),fill='#41576c')
for j,(name,label) in enumerate([('render-first.ppm','開始 q=15,982,150'),('render-last.ppm','終了 q=15,992,686')]):
 x=30+j*565;img=Image.open(C/'evidence/A-main'/name).resize((540,338));im.paste(img,(x,115));d.text((x,460),label,font=F(20,True),fill='#112539')
d.text((28,507),'実native 3組ずつ交互比較（CPUとwallを分離）',font=F(24,True),fill='#112539')
for j,mode in enumerate(('fixed','switch')):
 x=30+j*565;y=550;d.rounded_rectangle((x,y,x+540,y+303),16,fill='white',outline='#d9e2eb');d.text((x+15,y+10),'固定画角' if j==0 else '短期切替',font=F(21,True),fill='#112539')
 for i,(label,k,mx) in enumerate([('復元含む描画CPU','cpu_render_mean_ms_median',.65),('全体CPU','cpu_total_mean_ms_median',1.8),('wall p95','wall_p95_ms_median',3.)]):
  yy=y+48+i*73;d.text((x+15,yy),label,font=F(16),fill='#314d63')
  for z,(v,c) in enumerate([('duplicate','#93a7bc'),('unique','#087e8b')]):
   val=q[mode+'-'+v][k];dy=yy+24+z*18;d.rounded_rectangle((x+15,dy,x+15+min(val/mx,1)*390,dy+13),4,fill=c);d.text((x+425,dy-4),f'{val:.3f}ms',font=F(13),fill='#112539')
 d.text((x+15,y+272),'灰＝重複復元　青＝一意復元',font=F(15),fill='#41576c')
d.text((28,877),'画素・深度差0。復元上限は改善したが、wall tailは条件依存。',font=F(21),fill='#ac5b28')
im.save(R/'comparison.png')
