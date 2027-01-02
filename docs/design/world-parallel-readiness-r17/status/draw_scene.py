from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parent;R=P.parent/'contract/evidence'
im=Image.new('RGB',(1360,1010),'#111c2e');d=ImageDraw.Draw(im);font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
def t(p,s,n=24,c='#e9f1ff'):d.text(p,s,font=ImageFont.truetype(font,n,index=0),fill=c)
t((32,20),'R17｜実エンジン：年越しで変わる権限と同じ身体',32)
for i,(n,caption) in enumerate([('A-finish/render-first.ppm','開始：同じリヴ・同じ家具'),('A-finish/render-last.ppm','既存完了許可：家具495 mm移動'),('A-strict/render-last.ppm','期限打切り：家具211 mm移動、完了なし'),('A-late-start/render-last.ppm','年越し後に新規開始：作用拒否')]):
 pic=Image.open(R/n).convert('RGB');pic.thumbnail((640,350));x=26+(i%2)*674;y=85+(i//2)*440;im.paste(pic,(x,y));t((x,y+pic.height+12),caption,25)
t((35,960),'水色の簡易カプセルは同じ個体ID。本格的なヒトリヴの造形・全接触とは別の限定実証。',20,'#b8c9dc')
im.save(P/'R17-native-scene.png')
