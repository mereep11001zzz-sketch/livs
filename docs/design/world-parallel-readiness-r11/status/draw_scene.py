from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parent;R=P.parent/'contract/evidence'
im=Image.new('RGB',(1360,610),'#111c2e');d=ImageDraw.Draw(im);font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
def t(p,s,n=24,c='#e9f1ff'):d.text(p,s,font=ImageFont.truetype(font,n,index=0),fill=c)
t((32,20),'R11｜同一nativeシーンの実CPU描画（実証用・製品外観ではない）',32)
for i,(name,caption) in enumerate([('render-first.ppm','開始：扉閉／代理身体・箱・リヴ登録'),('render-last.ppm','終了：扉開／リヴ移動・代理身体と箱停止')]):
 pic=Image.open(R/'A-alt78'/name).convert('RGB');x=26+i*674;im.paste(pic,(x,95));t((x,502),caption,27)
t((35,558),'同一の家具・扉・リヴ・物理代理のID。位置・時刻・保存を共通化した限定候補。',23,'#b8c9dc')
im.save(P/'R11-native-scene.png')
