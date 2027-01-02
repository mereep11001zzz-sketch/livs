#!/usr/bin/env python3
from pathlib import Path
import json,csv,sys
from PIL import Image,ImageDraw,ImageFont
C=Path(sys.argv[1]);W=Path(sys.argv[2]);O=Path(sys.argv[3])
def F(s,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',s,index=0)
im=Image.new('RGB',(1320,1030),'#13202b');d=ImageDraw.Draw(im)
d.text((22,15),'R20 ｜ 同じ物体の受け渡し・2人の共同作業',font=F(33,True),fill='white')
d.text((23,62),'実コミット姿勢の独立CPU描画。権限・同意・作業結果は物理画像とは別の台帳。',font=F(19),fill='#cad7e5')
def frame(path,x,y,w=620,h=388):
 p=Image.open(path).convert('RGB');p.thumbnail((w,h));im.paste(p,(x,y))
def text(x,y,s,c='#cad7e5',size=18,b=False):d.text((x,y),s,font=F(size,b),fill=c)
# The pixels are from the actual committed ledger, no synthetic pose.
text(22,103,'1. 物体Aの受け渡し',size=25,b=True,c='white')
frame(W/'handoff/frame-240.ppm',18,138,620,388);frame(W/'handoff/frame-661.ppm',668,138,620,388)
text(22,535,'tick240 ｜ Aya が物体101を使用',c='#78d4c2',size=20,b=True)
text(22,565,'receipt 190031 → 解放',size=18)
text(672,535,'tick661 ｜ Ren が同じ物体101を使用',c='#e8b059',size=20,b=True)
text(672,565,'旧receipt190031は拒否／新receipt200031を確立',size=17)
d.line((20,605,1300,605),fill='#526d7f',width=1)
text(22,621,'2. 同じ物体Aを2人で共同使用',size=25,b=True,c='white')
frame(W/'coop/frame-240.ppm',20,661,530,331)
text(575,663,'同じ物理tick240、同じ画像',c='#a6ebcc',size=22,b=True)
text(575,704,'Ayaの寄与 receipt200041',c='#78d4c2',size=20)
text(575,737,'→ 結果の確定は拒否（もう1人が未完了）',size=17)
text(575,770,'Renの寄与 receipt200042',c='#e8b059',size=20)
text(575,803,'→ 共同結果 receipt200050 を1件だけ確定',size=17)
text(575,842,'同じreceiptの再要求：結果を重複生成しない',size=17)
text(575,882,'片方だけの作業・同意なし：共同結果なし',size=17)
text(23,1001,'※ 画面は物理姿勢・遮蔽の証拠、receiptは実台帳の状態。両者を混同しない。',size=16)
im.save(O)
