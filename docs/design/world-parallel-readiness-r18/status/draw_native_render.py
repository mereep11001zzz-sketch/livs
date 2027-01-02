from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
p=Path(__file__).resolve().parent;f='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
im=Image.new('RGB',(1200,1200),'#101b2c');d=ImageDraw.Draw(im);font=lambda n:ImageFont.truetype(f,n,index=0)
d.text((40,24),'R18 実ネイティブ描画｜同じ世界',font=font(40),fill='#f0f5ff')
for i,(name,caption) in enumerate([('render-first.ppm','初期状態'),('render-last.ppm','AとBの実利用後')]):
 a=Image.open(p.parent/'contract/evidence/A-main'/name).convert('RGB')
 # same source crop/nearest zoom for comparison, no synthesized pixels except display scale
 a=a.crop((140,95,590,315)).resize((1035,506),Image.Resampling.NEAREST)
 y=90+i*535
 d.text((45,y),caption,font=font(28),fill='#b9cce5')
 im.paste(a,((1200-a.width)//2,y+40))
d.rounded_rectangle((22,1151,1178,1198),8,fill='#101b2c')
d.text((40,1156),'CPU原画を同一範囲・同倍率拡大。完成したゲーム画面ではない。',font=font(24),fill='#f5d4a5')
im.save(p/'R18-native-render.png')
