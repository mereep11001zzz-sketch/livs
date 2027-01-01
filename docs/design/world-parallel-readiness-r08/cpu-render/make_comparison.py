from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageChops
import csv, statistics
r=Path(__file__).resolve().parent
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def f(n):return ImageFont.truetype(font,n,index=0)
can=Image.new('RGB',(1360,1110),'#13212a');d=ImageDraw.Draw(can)
d.text((30,20),'LIVS R08 | CPU描画の比較',font=f(36),fill='#e9f4f8')
d.text((30,72),'家具の実形状・既存レンダラーを維持した静的深度キャッシュ',font=f(22),fill='#c6d9e6')
for i,layout in enumerate(['A-alt78','B-full-test-room']):
 a=r/'results'/layout;y=126+i*485
 d.text((30,y),layout,font=f(25),fill='#70e4c3')
 times=list(csv.DictReader((a/'benchmark.csv').open()))
 med=lambda v:statistics.median(float(row['cpu_ms_per_frame']) for row in times if row['variant']==v)
 d.text((360,y),f'CPU中央値 {med("native"):.3f} → {med("cache"):.3f} ms/フレーム',font=f(22),fill='#d6e6ec')
 base=Image.open(a/'last-native.ppm');fast=Image.open(a/'last-cached.ppm')
 assert ImageChops.difference(base,fast).getbbox() is None
 for x,im,label in [(30,base,'既存 W142/R07'),(690,fast,'R08 CPU候補｜差分0画素')]:
  d.text((x,y+38),label,font=f(20),fill='#eaf4f8')
  can.paste(im,(x,y+72))
d.rectangle((0,1084,1360,1110),fill='#20343f')
d.text((30,1084),'限定実証：640×400、静的家具＋球形の操作対象。製品FPS、材質・動的照明・Windows試験は未確認。',font=f(16),fill='#eaf4f8')
can.save(r/'comparison.png',optimize=True)
