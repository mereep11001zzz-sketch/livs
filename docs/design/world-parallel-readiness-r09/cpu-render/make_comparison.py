from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageChops
import csv,statistics
r=Path(__file__).resolve().parent
fpath='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def f(n):return ImageFont.truetype(fpath,n,index=0)
im=Image.new('RGB',(1360,1230),'#13212a');d=ImageDraw.Draw(im)
d.text((30,16),'LIVS R09 | 実エンジン状態 × CPU描画候補',font=f(35),fill='#edf7ff')
d.text((30,64),'ドア、家具、2リヴ、Joltの箱の同一状態を再描画｜640×400',font=f(23),fill='#c5d9e3')
for i,L in enumerate(('A-alt78','B-full-test-room')):
 q=r/'results'/(L+'-r09-adaptive');y=110+i*458
 rows=list(csv.DictReader((q/'performance.csv').open()))
 med=lambda s,v:statistics.median(float(x['cpu_ms_per_frame']) for x in rows if x['scenario']==s and x['variant']==v)
 d.text((30,y),L,font=f(24),fill='#71e3c0')
 d.text((344,y),f'固定画角 CPU {med("0","full"):.3f} → {med("0","cache"):.3f} ms',font=f(22),fill='#dae8ee')
 a=Image.open(q/'last-baseline.ppm');b=Image.open(q/'last-candidate.ppm')
 assert ImageChops.difference(a,b).getbbox() is None
 for x,frame,lab in [(30,a,'既存全描画'),(690,b,'R09候補｜RGB・深度差0')]:
  d.text((x,y+36),lab,font=f(20),fill='#e5f3fa');im.paste(frame,(x,y+65))
# Last scene bottom is 1033; add compact performance comparison.
y=1050
d.rectangle((20,y,1340,1215),fill='#213842')
d.text((40,y+10),'実R09状態 569 × 3条件＝1,707比較（差0）',font=f(24),fill='#7ce3cf')
d.text((40,y+53),'固定画角: 高速化 ／ 視点・照明切替: 未改善 ／ 毎フレーム視点変更: 全描画に戻す',font=f(21),fill='#e7f5fa')
d.text((40,y+92),'現候補は実状態を読み取り専用で描画する別検証。製品120 FPS・全身描画・Windowsは未確認。',font=f(18),fill='#c5d5de')
im.save(r/'comparison.png',optimize=True)
