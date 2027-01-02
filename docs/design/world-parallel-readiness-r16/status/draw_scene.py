from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parent;R=P.parent/'contract/evidence'
im=Image.new('RGB',(1360,1010),'#111c2e');d=ImageDraw.Draw(im);font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
def t(p,s,n=24,c='#e9f1ff'):d.text(p,s,font=ImageFont.truetype(font,n,index=0),fill=c)
t((32,20),'R16｜実エンジン描画：同じリヴの簡易身体と家具（実証用）',32)
for i,(n,caption) in enumerate([('A-main/render-first.ppm','開始：同じリヴと家具の初期位置'),('A-main/render-last.ppm','成立側：実移動・接触後の家具変位'),('A-static-proof/render-last.ppm','固定家具：時間を満たすが物理効果なし'),('A-far/render-last.ppm','別目的地到着：距離が遠く作用拒否')]):
 pic=Image.open(R/n).convert('RGB');pic.thumbnail((640,350));x=26+(i%2)*674;y=85+(i//2)*440;im.paste(pic,(x,y));t((x,y+pic.height+12),caption,25)
t((35,960),'水色は同一リヴの簡易カプセル。人体・ゲーム外観・全接触の完成ではない。',20,'#b8c9dc')
im.save(P/'R16-native-scene.png')
