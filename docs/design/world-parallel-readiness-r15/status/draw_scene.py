from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parent;R=P.parent/'contract/evidence'
im=Image.new('RGB',(1360,1010),'#111c2e');d=ImageDraw.Draw(im);font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
def t(p,s,n=24,c='#e9f1ff'):d.text(p,s,font=ImageFont.truetype(font,n,index=0),fill=c)
t((32,20),'R15｜実エンジンCPU描画：複数用事と家具の物理結果（実証用）',32)
for i,(f,caption) in enumerate([('A-main/render-first.ppm','開始：同じ街区・同じ物理初期状態'),('A-main/render-last.ppm','成立側：有限力で家具移動、4用事完了'),('A-static/render-last.ppm','固定家具対照：結果確定なし'),('A-ordinary-yield/render-last.ppm','別の用事から元の場所へ戻る：結果未確定')]):
 pic=Image.open(R/f).convert('RGB');pic.thumbnail((640,350));x=26+(i%2)*674;y=85+(i//2)*440;im.paste(pic,(x,y));t((x,y+pic.height+12),caption,25)
t((35,960),'実native出力。描画・物理代理の証拠で、実人体・製品外観の合格ではない。',20,'#b8c9dc')
im.save(P/'R15-native-scene.png')
