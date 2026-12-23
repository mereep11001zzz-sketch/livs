from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json,numpy as np,csv
P=Path(__file__).parent
masks=np.load(P/'aligned-masks.npz')
rows=list(csv.DictReader((P/'summary.csv').open()))
H={'M01':1800,'F01':1700}
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';bold='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def f(n,b=False):return ImageFont.truetype(bold if b else font,n)
def overlay(a,b):
 bg=np.zeros((*a.shape,3),dtype=np.uint8);bg[:]=(241,245,248)
 bg[a&b]=(111,123,139);bg[a&~b]=(29,151,156);bg[b&~a]=(219,118,42)
 return Image.fromarray(bg)
for person in H:
 im=Image.new('RGB',(1800,1190),'#f1f4f7');d=ImageDraw.Draw(im)
 d.text((45,23),f'{person}｜左右・正背面の候補図は、同一3Dとは言えない',font=f(46,True),fill='#182d40')
 d.text((45,88),'R03の既存画像を解析。原画補完・側背面は候補のまま。新しい人体モデルや採用寸法ではない。',font=f(27),fill='#536475')
 for j,(p,v1,v2,lab) in enumerate([('front-back','front','back','正面と反転背面'),('left-right','left','right','左側と反転右側')]):
  x=45+j*860;y=147
  d.rounded_rectangle((x,y,x+850,1085),radius=24,fill='white',outline='#cbd5df',width=2)
  rr=[r for r in rows if r['person']==person and r['pair']==p];ss=next(r for r in rr if r['threshold']=='32')
  d.text((x+25,y+16),lab,font=f(36,True),fill='#182d40')
  d.text((x+25,y+70),f"重なり {float(ss['overlap_percent']):.2f}%  （3閾値 {min(float(r['overlap_percent']) for r in rr):.2f}–{max(float(r['overlap_percent']) for r in rr):.2f}%）",font=f(25),fill='#536475')
  a=masks[person+'_'+p+'_A'];b=masks[person+'_'+p+'_B']
  # display common y scale for pair; centered crop no local deformation
  ov=overlay(a,b);box=(int(ov.width/2-220),0,int(ov.width/2+220),ov.height)
  ov=ov.crop(box); sc=700/ov.height;ov=ov.resize((round(ov.width*sc),700),Image.Resampling.NEAREST)
  ox=x+435;oy=y+132;im.paste(ov,(ox,oy))
  for z in range(200,H[person]+1,200):
    yy=oy+round((H[person]-z)*700/H[person])
    d.line((ox,yy,ox+ov.width,yy),fill='#d1dbe5',width=1)
    d.text((ox+ov.width+3,yy-10),str(z),font=f(15),fill='#677d8d')
  d.text((ox+ov.width+8,oy+710),'mm換算',font=f(16),fill='#677d8d')
  for k,v in enumerate([v1,v2]):
    crop=Image.open(P/f'{person}-{v}-crop.png').convert('RGB')
    mask=Image.open(P/f'{person}-{v}-mask.png').convert('L')
    meta=next(z for z in json.loads((P/'segmentation.json').read_text()) if z['person']==person and z['view']==v and z['threshold']==32)
    top=meta['top']-meta['crop'][1];floor=meta['floor']-meta['crop'][1]
    crop=Image.composite(crop,Image.new('RGB',crop.size,'#ffffff'),mask).crop((0,top,crop.width,floor+1))
    if k==1:crop=crop.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    crop=crop.resize((round(crop.width*410/crop.height),410),Image.Resampling.LANCZOS);cx=x+20+k*200;cy=oy+120
    im.paste(crop,(cx+(187-crop.width)//2,cy))
    d.text((cx,oy+545),('A 正面' if v=='front' else 'B 背面反転' if v=='back' else 'A 左側' if v=='left' else 'B 右側反転'),font=f(23),fill='#334357')
  d.text((x+25,oy+590),'身長をそろえた抽出画像',font=f(22),fill='#536475')
  d.text((x+25,oy+760),'共通:',font=f(24),fill='#6f7b8b')
  d.rectangle((x+116,oy+765,x+139,oy+788),fill='#6f7b8b')
  d.text((x+160,oy+760),'Aのみ:',font=f(24),fill='#1d979c')
  d.rectangle((x+263,oy+765,x+285,oy+788),fill='#1d979c')
  d.text((x+310,oy+760),'Bのみ:',font=f(24),fill='#db762a')
  d.rectangle((x+410,oy+765,x+432,oy+788),fill='#db762a')
 d.text((45,1110),'同じ正投影・同じ立位なら反対方向の外輪郭は一致する。今回は見かけの身長校正と横移動のみ。',font=f(25),fill='#536475')
 d.text((45,1146),'数値は画像間の差であって実寸の誤差ではない。姿勢・描画・衣服・遮蔽の違いを含む。床付近と頭頂付近は集計除外。',font=f(22),fill='#536475')
 im.save(P/f'{person}-silhouette-review.png')
