from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parent;R=P.parent/'contract/evidence'
im=Image.new('RGB',(1360,1010),'#111c2e');d=ImageDraw.Draw(im);font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
def t(p,s,n=24,c='#e9f1ff'):d.text(p,s,font=ImageFont.truetype(font,n,index=0),fill=c)
t((32,20),'R14｜実エンジンCPU描画：中断・代替目的地・再開（実証用）',32)
for i,(f,caption) in enumerate([('r14-audit/cut165-first/render-last.ppm','tick165：探索予算に到達'),('r14-audit/cut183-first/render-last.ppm','tick183：代替目的地へ実到着'),('r14-audit/cut421-first/render-last.ppm','tick421：家具移動後に視線を変更'),('A-alt78/render-last.ppm','tick521：元目標へ到着済み（450）')]):
 pic=Image.open(R/f).convert('RGB');pic.thumbnail((640,350));x=26+(i%2)*674;y=85+(i//2)*440;im.paste(pic,(x,y));t((x,y+pic.height+12),caption,27)
t((35,960),'同じリヴ・家具・タスクの実画像。身体代理は別の物理存在。外観品質は未認定。',20,'#b8c9dc')
im.save(P/'R14-native-scene.png')
