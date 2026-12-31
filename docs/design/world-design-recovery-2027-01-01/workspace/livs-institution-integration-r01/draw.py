from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json,csv
P=Path(__file__).parent
a=json.loads((P/'audit.json').read_text())
im=Image.new('RGB',(1500,1680),'#f1f5f8');d=ImageDraw.Draw(im)
fp='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';fb='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def txt(x,y,s,z=29,c='#152c3e',bold=False):d.text((x,y),s,font=ImageFont.truetype(fb if bold else fp,z),fill=c)
def card(x,y,w,h,color='#ffffff'):d.rounded_rectangle((x,y,x+w,y+h),radius=19,fill=color)
def line(x,y,xx,yy,c='#7992a4'):d.line((x,y,xx,yy),fill=c,width=4)
def title(x,y,s):txt(x,y,s,34,'#1e4058',True)
d.rectangle((0,0,1500,178),fill='#18384b')
txt(54,30,'LIVS｜177国の制度を生活につなぐ',53,'white',True)
txt(56,105,'国内・国際制度の統合監査 R01　　設計候補／実装未検証',29,'#c9e2ed')
for i,(big,label) in enumerate([('177','国・地域'),('3,186','適用条件'),('1,486','国際承認条件')]):
 x=50+i*475;card(x,210,450,140);txt(x+30,224,big,54,'#247888',True);txt(x+30,298,label,29)
title(54,385,'01　国内の6統治型 × 4地方構造')
labels=[('議会共和制',44),('大統領制',37),('合議・評議会制',26),('立憲君主・議会制',26),('半大統領制',23),('行政主導・選任制',21)]
card(50,445,700,370);card(775,445,675,370)
for i,(label,n) in enumerate(labels):
 y=470+i*52;txt(72,y,label,25);d.rounded_rectangle((350,y+6,350+n*6.7,y+33),radius=8,fill='#4b91b2');txt(665,y,str(n),25)
for i,(label,n) in enumerate([('地方自治・分権型',62),('単一制',49),('小規模単一・共同自治型',43),('連邦制',23)]):
 y=478+i*75;txt(797,y,label,25);d.rounded_rectangle((1115,y+6,1115+n*4.0,y+33),radius=8,fill='#64a68a');txt(1390,y,str(n),25)
title(54,845,'02　制度が適用される順序')
for i,(lab,sub) in enumerate([('法律の有効版','日時・法域'),('権限と承認','議会・地方'),('資格・契約','リヴごと'),('予算・供給','実枠・人員'),('実行・記録','一度だけ')]):
 x=50+i*284;card(x,907,263,130,'#dfecea');txt(x+15,922,lab,29,'#195a52',True);txt(x+15,975,sub,26)
 if i<4:txt(x+264,943,'→',25,'#488c82')
title(54,1070,'03　通貨・招待・越境権は別')
card(50,1135,1400,195)
txt(78,1152,'修正前',26,'#966627',True);txt(285,1150,'177国すべてが共同通貨フラグ',35,'#8c4838')
txt(78,1214,'修正後',26,'#287c69',True);txt(285,1210,'137国 独立通貨　＋　40国 共同通貨候補',35,'#155e52',True)
txt(78,1275,'※ 同じ通貨でも税・保険・査証・通関は独立。国際機関の招待は加盟ではない。',26)
title(54,1363,'04　確定と未確定を切り分ける')
card(50,1422,1400,195)
txt(78,1439,'候補コードの照合',28,'#176b65',True);txt(470,1439,'8,994 / 8,994　一致',34,'#176b65',True)
txt(78,1496,'合成テスト',28,'#176b65',True);txt(470,1496,'28,448 / 28,448　一致',34,'#176b65',True)
txt(78,1555,'実際の法・条約・予算・能力',28,'#a05243',True);txt(685,1555,'未検証／正式採用なし',31,'#a05243',True)
txt(55,1631,'生活拠点未解決 8国　｜　旧人口版 172国をP0へ分離　｜　政府所在地5国は候補',25,'#415a6a')
im.save(P/'LIVS-institution-integration.png')
