from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import csv,json
P=Path(__file__).parent; a=json.loads((P/'audit.json').read_text())
r={(x['country_id'],x['scenario']):x for x in csv.DictReader((P/'708-household-comparisons.tsv').open(),delimiter='\t')}
im=Image.new('RGB',(1500,1710),'#f2f5f7');d=ImageDraw.Draw(im)
fp='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';fb='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def tx(x,y,s,z=29,c='#203a49',bold=False):d.text((x,y),s,font=ImageFont.truetype(fb if bold else fp,z),fill=c)
def card(x,y,w,h,c='#fff'):d.rounded_rectangle((x,y,x+w,y+h),radius=20,fill=c)
d.rectangle((0,0,1500,176),fill='#17394a');tx(52,30,'LIVS｜法律・税・給付の具体設計',52,'#fff',True);tx(55,105,'177国の制度差を残す　設計候補 R01 ／ 実際の法貨・財政は未検証',29,'#d7e8ed')
for i,(big,small) in enumerate([('2,478','国別法案'),('708','家計比較'),('531','財政シナリオ')]):
 x=50+475*i;card(x,209,450,140);tx(x+26,221,big,54,'#277a87',True);tx(x+26,297,small,28)
tx(56,388,'01　同じ給与で比較すると制度差が見える',35,'#1d4057',True)
tx(56,441,'比較用：月収24万リン相当、税抜買物8万、医療請求4.8万（現地通貨の為替ではない）',25)
for i,c in enumerate(['N01','N03','N08','P147']):
 x=51+i*355;w=334;card(x,501,w,380)
 q=r[(c,'median')];tx(x+17,520,q['name'],32,'#214c63',True)
 vals=[('所得税＋本人保険＋VAT','monthly_employee_and_consumption_burden'),('給与手取り','net_wage'),('医療自己負担','health_eligible_copay'),('満額年金/月','pension_full_month'),('失業給付/月','unemp_month')]
 for j,(label,k) in enumerate(vals):
  yy=576+j*58;tx(x+17,yy,label,22);tx(x+17,yy+24,f"{int(q[k]):,}",27,'#247b70',True)
tx(56,914,'02　税率と給付条件を数値化',34,'#1d4057',True)
for i,(title,detail) in enumerate([('消費税','7〜12%'),('医療自己負担','10〜25%'),('年金受給年齢','65〜67歳'),('失業給付期間','3〜6世界月')]):
 x=50+i*355;card(x,974,334,118,'#e1eceb');tx(x+18,989,title,27);tx(x+18,1032,detail,34,'#21665f',True)
tx(56,1122,'03　財源と支出の逆算：仮定別の不足国数',34,'#1d4057',True)
card(50,1180,1400,248)
for i,(lab,n,m) in enumerate([('低',0,177),('標準',68,109),('高',132,45)]):
 y=1204+69*i;tx(73,y,lab,28);left=230;full=1030
 if n:d.rounded_rectangle((left,y+5,left+int(full*n/177),y+38),radius=8,fill='#519d87')
 if m:d.rounded_rectangle((left+int(full*n/177),y+5,left+full,y+38),radius=8,fill='#c26c59')
 tx(1280,y,f'{m}国不足',25,'#9a4b3b',True)
tx(56,1453,'04　標準ケースの財源調整（税率の正式変更なし）',32,'#1d4057',True)
for i,(n,lab,col) in enumerate([(68,'変更不要','#287c69'),(52,'範囲内で試算解消','#426c9c'),(57,'不足が残る','#9f4e3f')]):
 x=51+i*475;card(x,1510,450,120);tx(x+24,1520,f'{n}国',43,col,True);tx(x+24,1581,lab,25)
tx(55,1652,'数値境界チェック 4,949件一致｜実賃金・実税収・実際の施設供給を検証する工程は別',24,'#3e5869')
im.save(P/'LIVS-domestic-policy-comparison.png')
