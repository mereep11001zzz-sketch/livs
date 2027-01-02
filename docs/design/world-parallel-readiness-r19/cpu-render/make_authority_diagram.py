from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import csv,json,hashlib,sys
C=Path(sys.argv[1]);R=Path(sys.argv[2]);out=Path(sys.argv[3])
D=C/'evidence';p=[D/'A-main19',D/'A-contention19'];rows=[list(csv.DictReader((v/'render-ledger.tsv').open(),delimiter='\t')) for v in p]
assert rows[0]==rows[1][:len(rows[0])]
assert (p[0]/'render-last.ppm').read_bytes()==(p[1]/'render-last.ppm').read_bytes()
proofs=[json.loads((v/'task-stats.json').read_text())['proofs'] for v in p]
def font(size,bold=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc',size,index=0)
im=Image.new('RGB',(1320,785),'#13202b');d=ImageDraw.Draw(im)
d.text((24,18),'R19 ｜ 同じ画面でも、権限・結果の履歴は別',font=font(35,True),fill='#ffffff')
d.text((24,66),'実物理の共通271状態が完全一致 ｜ 終端RGB画像も同一 ｜ 操作の証明は別の台帳で検証',font=font(19),fill='#cad7e5')
titles=['A：別々の物体を同時に使用','B：同じ枠を競合 → 別の物体へ']
colors={'Aya':'#78d4c2','Ren':'#e8b059','A':'#b78a46','B':'#65a36e'}
bounds=[r for r in csv.DictReader((R/'results/actual-main-fixed/region-oracle.csv').open()) if int(r['scenario'])==0 and int(r['tick'])==270]
for i,v in enumerate(p):
 x=18+650*i;d.text((x,106),titles[i],font=font(25,True),fill='#ffffff')
 frame=Image.open(v/'render-last.ppm').convert('RGB')
 over=ImageDraw.Draw(frame)
 for r in bounds:
  box=tuple(float(r[k]) for k in ['xmin','ymin','xmax','ymax']);col=colors[r['object']]
  over.rectangle(box,outline=col,width=2);over.text((box[0],box[1]-13),r['object'],font=font(12,True),fill=col)
 im.paste(frame,(x,145));d.text((x,553),'描画：同一   ｜   台帳：個別',font=font(20,True),fill='#a6ebcc')
 y=591
 for q in proofs[i]:
  actor='Aya' if q['actor']==1 else 'Ren';obj='A' if q['object']==101 else 'B'
  text=f'{actor} → 物体{obj}   token {q["token"]}   receipt {q["receipt"] or "なし"}'
  d.text((x+6,y),text,font=font(19),fill=colors[actor]);y+=34
 d.text((x,706),f'世界の状態数 {len(rows[i])}（初期含む）',font=font(17),fill='#cad7e5')
d.line((22,744,1298,744),fill='#567084',width=1)
d.text((23,751),'図中の色枠は識別補助。画像から物理効果・予約・利用権限を推論していない。',font=font(17),fill='#cad7e5')
im.save(out)
