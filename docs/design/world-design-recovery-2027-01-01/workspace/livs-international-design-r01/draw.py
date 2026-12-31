from PIL import Image,ImageDraw,ImageFont
import numpy as np,csv,json
from pathlib import Path
p=Path(__file__).parent;b=p.parent
def tab(f):return list(csv.DictReader((p/f).open(),delimiter='\t'))
g=list(csv.DictReader((b/'livs-history-society-r05/geo-177-crosswalk.tsv').open(),delimiter='\t'))
r=tab('177-currency-ledger.tsv');c=tab('6-shared-currency-charters.tsv')
f='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';fb='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def t(d,x,y,s,n=27,c='#152d40',bold=False):d.text((x,y),s,font=ImageFont.truetype(fb if bold else f,n),fill=c)
def panel(d,box):d.rounded_rectangle(box,20,fill='white')
geo=np.load(b/'livs-history-society-r05/geo-source/territory.npz');territ=geo['territorial_index_candidate'];land=geo['physical_land_candidate'].astype(bool);H,W=land.shape
colors={'CU01':(52,122,175),'CU02':(190,133,62),'CU03':(152,102,177),'CU04':(70,151,120),'CU05':(207,103,127),'CU06':(83,168,181)}
rgb=np.zeros((H,W,3),np.uint8);rgb[:]=[191,218,236];rgb[land]=[216,220,212]
by={x['country_id']:x for x in r}
for x in g:
 uid=by[x['country_id']]['currency_id']
 if uid in colors:rgb[territ==int(x['stable_grid_index'])]=colors[uid]
MW,MH=1680,840;iy=np.clip(((1-np.sin(np.radians(90-(np.arange(MH)+.5)*180/MH)))*H/2).astype(int),0,H-1);ix=(np.arange(MW)*W/MW).astype(int)
im=Image.new('RGB',(1790,1430),'#f3f6fa');d=ImageDraw.Draw(im);t(d,48,26,'LIVS　6共同通貨圏の設計候補',46,bold=True);t(d,48,92,'既存40国の通貨IDと名称を維持。残り137国は各国独自通貨。国境・加盟・法貨は変更しない。',27,'#536679')
im.paste(Image.fromarray(rgb[np.ix_(iy,ix)]),(55,160))
for n,x in enumerate(c):
 row=n//3;cc=n%3;xx=55+cc*565;yy=1022+row*135
 d.rounded_rectangle((xx,yy,xx+535,yy+119),16,fill='white')
 d.rounded_rectangle((xx+15,yy+16,xx+44,yy+47),5,fill=colors[x['currency_id']]);t(d,xx+55,yy+8,f"{x['name']} ({x['code']}) {x['count']}国",30,bold=True)
 t(d,xx+16,yy+61,f"交渉{ x['negotiation_candidate_year']} → 発行案{x['issue_candidate_year']}年",24,'#365272')
t(d,55,1302,'143通貨コード　｜　6共同発行主体候補　｜　40参加候補国の国内承認・批准を個別化',31,bold=True)
t(d,55,1360,'発行案は同一本文・批准・清算・準備金・実資金が揃う場合のみ。為替レート／法貨の実運用は未確定。',25,'#536679')
im.save(p/'LIVS-shared-currencies-40.png')
char=tab('13-charters.tsv')
im=Image.new('RGB',(1720,1300),'#f3f6fa');d=ImageDraw.Draw(im);t(d,48,26,'LIVS　国際機関と条約の設計',46,bold=True)
t(d,48,94,'7世界機関＋6地域協議会＋6共同通貨協議候補。世界を単一の組織が支配しない。',27,'#536679')
panel(d,(45,155,1675,655));t(d,72,171,'世界共通の7機関：各分野の権限を分離',32,bold=True)
for n,x in enumerate(char[:7]):
 xx=72+(n%2)*790; yy=242+(n//2)*98
 t(d,xx,yy,x['name'],29,bold=True);t(d,xx,yy+44,f"憲章協議案 {x['opening_year']}年 / 本部候補 {x['headquarters_seat_candidate']}",24,'#486276')
panel(d,(45,684,1675,925));t(d,72,699,'地域協議会6組織・177国への地域招待候補',31,bold=True)
for n,x in enumerate(char[7:]):
 xx=72+(n%2)*790; yy=767+(n//2)*48
 t(d,xx,yy,f"{x['organization_id']} {x['name']}",25,'#365272',True)
panel(d,(45,950,1675,1250));t(d,72,965,'条約の成立条件：15本文候補・105手続き記録案',32,bold=True)
labs=['協議','署名','国内承認','批准','発効']
for n,x in enumerate(labs):
 xx=75+n*315;d.rounded_rectangle((xx,1040,xx+240,1120),15,fill=['#e7edf4','#e3edf4','#e1eddc','#e8e6f1','#d6ebdf'][n]);t(d,xx+36,1057,x,32,bold=True)
 if n<4:t(d,xx+251,1058,'→',33,'#365272',True)
t(d,75,1160,'署名しただけでは、国境通過・関税優遇・移住・共同通貨・支援は成立しない。',27,'#52677b')
im.save(p/'LIVS-international-organizations.png')
# Third panel 370 discussions and historic geometry condition; show 15 individualized titles concise.
im=Image.new('RGB',(1650,1160),'#f3f6fa');d=ImageDraw.Draw(im);t(d,48,25,'国際交流と条約：370の協議候補',45,bold=True)
t(d,50,90,'旧359候補を維持し、新たな現代地理接触11組を補完。友好度・国交・通行権は未確定。',26,'#536679')
panel(d,(45,145,1605,350));t(d,72,165,'旧359組 ＋ 新11組 ＝ 370組',37,bold=True)
t(d,73,231,'現代陸接触327組：旧316組すべて継続、11組追加。古代交流16件は別台帳。',26,'#365272')
t(d,73,289,'古代交流の現代経路候補：陸9・海5。2陸区間は6%条件の経路なし。',25,'#536679')
panel(d,(45,375,1605,1085));t(d,72,393,'15の具体的な条約本文案',32,bold=True)
for n,x in enumerate(tab('15-treaty-design-candidates.tsv')):
 yy=457+(n%8)*70;xx=72+(n//8)*765
 t(d,xx,yy,f"{x['treaty_id']}　{x['title']}",26,bold=True)
 t(d,xx+5,yy+34,f"{x['country_a']} × {x['country_b']} / 発効候補 {x['effect_candidate'].split('-')[0]}年",21,'#536679')
t(d,50,1109,'本文の版、国内権限、資金・施設・輸送条件を照合。164件の合成契約チェック一致（実装試験ではない）。',24,'#536679')
im.save(p/'LIVS-international-treaty-audit.png')
