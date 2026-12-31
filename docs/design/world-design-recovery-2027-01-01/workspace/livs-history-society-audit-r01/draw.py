import json
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
p=Path(__file__).resolve().parent;a=json.loads((p/'audit.json').read_text())
im=Image.new('RGB',(1320,1200),'#f3f6fb');d=ImageDraw.Draw(im)
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';bold='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def t(x,y,s,n=28,c='#17283a',b=False):
 d.text((x,y),s,font=ImageFont.truetype(bold if b else font,n,index=0),fill=c)
def panel(x,y,w,h):d.rounded_rectangle((x,y,x+w,y+h),radius=24,fill='white')
t(56,35,'LIVS  世界設定・統合監査',48,b=True);t(58,101,'177国 × 30領域   |   構造照合と設計不足を分ける',29,'#496179')
for x,n,l in [(56,'177 / 177','国別草案'),(472,'626 / 626','365日暦の区間照合'),(888,'397 / 397','拠点の自国領域照合')]:
 panel(x,165,376,137);t(x+24,177,n,44,'#11756c',True);t(x+24,242,l,26)
panel(56,330,1208,526);t(82,349,'領域別の「候補あり」／「不足」',34,b=True);t(84,397,'候補 ≠ 正式採用。実際の国別制度・歴史は未確定。',24,'#496179')
labels=[('国名・地理・人口',177),('政府所在地ID',172),('国際招待プロフィール',172),('地理所属ラベル',145),('言語名',175),('語族仮説',30),('行事の月日',140),('建国・国境版・法の効力',0)]
for j,(l,n) in enumerate(labels):
 y=450+j*47;t(84,y,l,24);x0=505;w=530
 d.rounded_rectangle((x0,y+8,x0+w,y+31),radius=10,fill='#f2c38f')
 if n:d.rounded_rectangle((x0,y+8,x0+w*n/177,y+31),radius=10,fill='#279489')
 t(1055,y,f'{n:3d} / 177',24,b=True)
panel(56,882,1208,262);t(82,900,'次に補完する順番',32,b=True)
for j,(num,title,desc) in enumerate([('1','世界史と建国・国境','国史と世界史の因果辺 0件'),('2','国別の制度・国際関係','共通候補から効力・権限へ'),('3','言語・文化・生活','語族・文化の偏りを解消')]):
 x=82+j*398; t(x,955,num,39,'#11756c',True);t(x+47,959,title,27,b=True);t(x,1019,desc,23,'#496179')
t(82,1094,'22群 構造PASS / 1群 要確認　　候補あり 3,666セル / 不足 1,644セル',24,'#17283a',True)
t(60,1151,'設計資料の監査。実装・実機・正式採用を意味しない。',22,'#496179')
im.save(p/'LIVS-177-world-audit.png')
