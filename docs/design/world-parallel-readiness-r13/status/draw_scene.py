from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parent;R=P.parent/'contract/evidence'
im=Image.new('RGB',(1360,1010),'#111c2e');d=ImageDraw.Draw(im);font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
def t(p,s,n=24,c='#e9f1ff'):d.text(p,s,font=ImageFont.truetype(font,n,index=0),fill=c)
t((32,20),'R13｜実エンジンCPU描画：動的障害・再観測（製品外観ではない）',32)
for i,(dd,f,caption) in enumerate([('A-alt78','render-first.ppm','開始：同じ初期配置'),('A-alt78','render-last.ppm','改善条件：目標へ到着'),('initial-260-no-scan','render-last.ppm','初回260：到達せず'),('A-stationary','render-last.ppm','120対照：家具が残る')]):
 pic=Image.open(R/dd/f).convert('RGB');pic.thumbnail((640,350));x=26+(i%2)*674;y=85+(i//2)*440;im.paste(pic,(x,y));t((x,y+pic.height+12),caption,27)
t((35,960),'同一物理代理・家具ID・扉・リヴ。実操作と世界時刻・保存の接続候補。',20,'#b8c9dc')
im.save(P/'R13-native-scene.png')
