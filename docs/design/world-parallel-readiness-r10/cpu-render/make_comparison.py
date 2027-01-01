from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
r=Path(__file__).resolve().parent
fpath='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def f(n):return ImageFont.truetype(fpath,n,index=0)
im=Image.new('RGB',(1360,1310),'#15242c');d=ImageDraw.Draw(im)
d.text((30,18),'LIVS R10 | ネイティブ実行中にCPU描画を接続',font=f(33),fill='#edf7ff')
d.text((30,62),'権威状態 → 描画候補・全描画を同じtickで比較（カメラは時間を進めない）',font=f(21),fill='#c8dbe5')
for i,L in enumerate(('A-alt78','B-full-test-room')):
 q=r/'results/live-replay-before-causal-fix'/L;y=108+i*460
 data=json.loads((r/'results/final-d'/L/'render-timing.json').read_text());n=json.loads((q/'render-stats.json').read_text())['frames']
 d.text((30,y),L,font=f(26),fill='#79e7c3')
 d.text((410,y),f'{n}状態 | 固定画角 {data["full_s"]/data["candidate_s"]:.2f}倍',font=f(22),fill='#e0eaf0')
 for x,when,lab in [(30,'first','開始時の実描画'),(690,'last','終端の実描画')]:
  a=Image.open(q/(f'render-{when}.ppm'))
  d.text((x,y+38),lab,font=f(20),fill='#e9f6fa');im.paste(a,(x,y+65))
y=1040;d.rectangle((20,y,1340,1290),fill='#253b45')
d.text((40,y+16),'実シーン885状態 × 3比較（固定・切替2方針）＝2,655',font=f(25),fill='#79e7c3')
d.text((40,y+57),'色・深度差 0 ／ 元ネイティブ全描画のRGB 0差',font=f(22),fill='#e9f6fa')
d.text((40,y+100),'固定画角2.41〜3.46倍。視点切替はまだ最適化候補を検証中。',font=f(21),fill='#e9f6fa')
d.text((40,y+149),'製品120FPS、リアルな全身描画、Windows実機は未確認。',font=f(19),fill='#c4d5df')
im.save(r/'comparison.png',optimize=True)
