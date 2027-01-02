from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,sys
R=Path(__file__).parent;C=Path(sys.argv[1])
im=Image.new('RGB',(1140,940),'#f4f7fa');d=ImageDraw.Draw(im)
F=lambda n,b=False:ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',n)
d.text((30,23),'R17｜同じ世界、異なる現地時刻',font=F(32,True),fill='#112539')
d.text((30,77),'実nativeの同一リヴと最終PPMを使った比較（日時ラベルは説明用）',font=F(20),fill='#41576c')
for j,(name,label,civil) in enumerate([('A-finish','閲覧者 −180分','2301年12月31日 19:00:11'),('validate-viewer-venue','閲覧者 ＋120分','2302年1月1日 00:00:11')]):
 x=30+j*565;img=Image.open(C/'evidence'/name/'render-last.ppm').resize((540,338));im.paste(img,(x,120));d.text((x,466),label,font=F(20,True),fill='#112539');d.text((x,502),civil,font=F(24,True),fill='#087e8b')
d.rounded_rectangle((30,565,1110,665),18,fill='white',outline='#d9e2eb')
d.text((52,580),'世界 q = 5,832,830,136　tick439　物理・AI・画像を同一に保持',font=F(23,True),fill='#112539')
d.text((52,623),'空入力で保存から再描画：1フレーム、trace0行、時計進行0。',font=F(20),fill='#41576c')
y=710;d.text((30,y),'会場年境界の実時計',font=F(24,True),fill='#112539')
d.line((130,y+88,1010,y+88),fill='#89a0b2',width=5)
for x,caption,detail in [(175,'tick349','年末'),(570,'tick350','年境界・開催締切'),(970,'tick351','新年')]:
 d.ellipse((x-10,y+78,x+10,y+98),fill='#087e8b');d.text((x-60,y+28),caption,font=F(18,True),fill='#112539');d.text((x-100,y+107),detail,font=F(18),fill='#41576c')
d.text((30,900),'実PPMは完全一致。画面内の日時HUDは未実装、ここでは説明ラベルを付加。',font=F(17),fill='#ac5b28')
im.save(R/'comparison.png')
# second visual, paired measurements
q=json.loads((R/'results/PAIRED-VERIFICATION.json').read_text())['summary']
im=Image.new('RGB',(1100,700),'#f4f7fa');d=ImageDraw.Draw(im)
d.text((30,24),'R17｜実nativeの反復比較',font=F(31,True),fill='#112539')
d.text((30,75),'同じ実状態・同じ画質、3組のCPU平均中央値（wallは別）',font=F(20),fill='#41576c')
for j,(title,keys,labels) in enumerate([('描画経路：短期切替',['switch-duplicate','switch-rank','switch-adaptive'],['重複','rank一意','adaptive']),('連続座標観測',['obs-reference','obs-fast'],['直接参照','fast'])]):
 x=30+j*535;y=135;d.rounded_rectangle((x,y,x+515,y+492),16,fill='white',outline='#d9e2eb');d.text((x+18,y+15),title,font=F(22,True),fill='#112539')
 fields=[('描画CPU ms/frame','cpu_render_mean_ms_median',.7),('観測CPU ms/tick','cpu_observation_mean_ms_median',.075),('全体CPU ms/tick','cpu_total_mean_ms_median',1.7),('wall p95 ms','wall_p95_ms_median',2.7)]
 for i,(label,k,scale) in enumerate(fields):
  yy=y+60+i*100;d.text((x+18,yy),label,font=F(16,True),fill='#314d63')
  for a,(key,col) in enumerate(zip(keys,['#93a7bc','#087e8b','#c19448'])):
   v=q[key][k];dy=yy+24+a*19;d.rounded_rectangle((x+18,dy,x+18+min(v/scale,1)*350,dy+14),4,fill=col);d.text((x+385,dy-3),f'{v:.3f}',font=F(14),fill='#112539')
 for a,(lab,col) in enumerate(zip(labels,['#93a7bc','#087e8b','#c19448'])):
  xx=x+18+a*145;d.rectangle((xx,y+457,xx+21,y+472),fill=col);d.text((xx+25,y+451),lab,font=F(15),fill='#112539')
d.text((30,658),'観測CPUは改善。adaptiveは通常duplicateのまま、万能な性能向上ではない。',font=F(19),fill='#ac5b28')
im.save(R/'performance.png')
