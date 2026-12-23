from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import json,hashlib
HERE=Path(__file__).parent
# Reference viewport from pinned R02 comparison sheet; unchanged except display crop/scale.
SRC=HERE/'F01-R02-review.jpg'
im=Image.open(SRC).convert('RGB')
face=im.crop((525,207,963,675))
side=im.crop((972,207,1418,675))
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
bold='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def screen(mode):
 out=Image.new('RGB',(1440,900),'#edf0ef');d=ImageDraw.Draw(out)
 def t(x,y,s,size=21,c='#20302f',b=False,anchor='lt'):
  d.text((x,y),s,font=ImageFont.truetype(bold if b else font,size,index=0),fill=c,anchor=anchor)
 def rect(a,fill,outline=None,r=14):d.rounded_rectangle(a,r,fill,outline,width=2 if outline else 0)
 def button(x,y,w,h,label,active=False):rect((x,y,x+w,y+h),'#146c66' if active else '#fff','#146c66' if active else '#ccd7d4',8);t(x+w/2,y+h/2,label,17,'#fff' if active else '#20413d',True,'mm')
 def slider(y,label,value,low,high,frac):
  t(1014,y,label,19,b=True);t(1376,y,value,18,'#0b6058',True,'rt')
  d.line((1022,y+48,1366,y+48),fill='#d4dbd9',width=8);d.line((1022,y+48,1022+344*frac,y+48),fill='#2a8277',width=8)
  x=1022+344*frac;d.ellipse((x-10,y+38,x+10,y+58),fill='#146c66',outline='#fff',width=2)
  t(1020,y+66,low,14,'#5c6a66');t(1370,y+66,high,14,'#5c6a66',anchor='rt')
 d.rectangle((0,0,1440,90),fill='#163e3b');t(35,23,'LIVS',30,'#fff',True);t(144,30,'人生を始める  /  個体の微調整',23,'#f3f5f4',True)
 t(1404,30,'設計画面案  •  3D未採用',18,'#d2e6df',anchor='rt')
 rect((22,112,220,794),'#fff');t(42,139,'調整する部位',20,b=True)
 for i,s in enumerate(['顔・輪郭','眼・眉','鼻・口','肌の特徴','身長・体型','性格']):
  y=190+i*65;rect((37,y,205,y+49),'#e2efeb' if i==3 else '#f3f5f4',r=9);t(49,y+13,s,19,'#14574f' if i==3 else '#34423d',i==3)
 t(42,622,'個体ID',15,'#5b6b65');t(42,652,'F01（見本）',20,b=True);t(42,707,'元の個体性を保持',16,'#146c66',True)
 rect((238,112,978,794),'#fff');t(260,137,'3Dプレビュー',23,b=True);t(947,141,'回転 / 拡大 / 部位選択',15,'#65736e',anchor='rt')
 # side-by-side views from saved design verification, no mark texture is painted.
 if mode=='reset':
  previews=[(face,'調整前（原本）'),(face,'初期値復元後')]
 else:
  previews=[(face,'正面'),(side,'斜めから確認')]
 for i,(p,label) in enumerate(previews):
  x=260+i*350; p=p.resize((332,355),Image.Resampling.LANCZOS);out.paste(p,(x,220));t(x+166,595,label,18,anchor='mt')
  if mode!='reset' and i==0:
   # UI point marker, not a rendered mole; input coordinate is illustrative.
   px,py=x+207,220+209;d.ellipse((px-15,py-15,px+15,py+15),outline='#00776f',width=4);d.line((px+14,py-7,x+296,py-45),fill='#00776f',width=2)
   rect((x+216,py-73,x+324,py-38),'#0c625b',r=6);t(x+270,py-55,'選択 M-07',13,'#fff',True,'mm')
 button(270,655,142,48,'正面',True);button(424,655,142,48,'左・右');button(578,655,142,48,'背面');button(732,655,218,48,'調整前と比較')
 t(260,723,'位置ハンドルはUI表示の見本。実肌のホクロ描画や移動は未検証。',15,'#576963')
 t(260,750,'参考表示：DV01 R02の灰色3D（造形不合格、製品用ではない）',15,'#576963')
 rect((994,112,1418,794),'#fff');t(1014,138,'肌の特徴  /  M-07',22,b=True);t(1014,175,'左頬・元の特徴を保持',17,'#586762')
 vals={'normal':('2.3 mm','62 %','.42 / .52'),'reject':('2.3 mm','62 %','.42 / .52'),'reset':('2.0 mm','55 %','.40 / .50')}[mode]
 slider(220,'大きさ',vals[0],'1.5 mm','2.5 mm',.8 if mode!='reset' else .5)
 slider(330,'濃さ',vals[1],'40 %','70 %',.73 if mode!='reset' else .5)
 t(1014,448,'位置  U / V',19,b=True);rect((1014,481,1380,529),'#f4f6f5','#ccd7d4',8);t(1030,494,vals[2],19)
 if mode=='reject':
  rect((1014,553,1398,637),'#ffe9e5','#be6556',8);t(1027,565,'範囲外のため変更しません',18,'#a33224',True);t(1027,598,'3.2 mm → 元の 2.3 mm を維持',15,'#a33224')
 elif mode=='reset':
  rect((1014,553,1398,637),'#e3f2e9','#9bbdae',8);t(1027,565,'元の特徴を復元しました',18,'#165c42',True);t(1027,598,'個体ID・マークID・履歴は同一',15,'#165c42')
 else:
  rect((1014,553,1398,637),'#e3f2e9','#9bbdae',8);t(1027,565,'調整案・未反映',18,'#165c42',True);t(1027,598,'許容値は説明用の仮数値',15,'#165c42')
 button(1014,672,114,46,'元に戻す');button(1143,672,114,46,'やり直す');button(1272,672,126,46,'初期値に')
 t(1014,751,'変更は確認後のみ世界に反映',16,'#586762')
 d.rectangle((0,815,1440,900),fill='#fff');button(35,834,140,47,'戻る');t(200,847,'経歴・家族・能力・個体IDは変更しない',18,'#53645d')
 button(1130,834,260,47,'確認して次へ',True)
 return out
for mode in ['normal','reject','reset']:
 f=HERE/f'{mode}.jpg';screen(mode).save(f,quality=94,subsampling=0)
report={f.name:{"size":list(Image.open(f).size),"sha256":hashlib.sha256(f.read_bytes()).hexdigest(),"bytes":f.stat().st_size} for f in HERE.glob('*.jpg') if f.name!='F01-R02-review.jpg'}
(HERE/'images.json').write_text(json.dumps(report,indent=2)+'\n')
