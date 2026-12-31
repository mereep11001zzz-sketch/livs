from pathlib import Path
import csv,collections as C
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parent
def t(n):return list(csv.DictReader((P/n).open(encoding='utf-8-sig'),delimiter='\t'))
def fn(n,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',n)
im=Image.new('RGB',(1500,1700),'#edf4f3');d=ImageDraw.Draw(im)
def tx(x,y,s,z=27,c='#214653',b=False):d.text((x,y),s,font=fn(z,b),fill=c)
def card(x,y,w,h):d.rounded_rectangle((x,y,x+w,y+h),radius=18,fill='white')
d.rectangle((0,0,1500,152),fill='#184a58');tx(42,22,'LIVS｜重点国再設計の比較結果',47,'white',True);tx(46,92,'177国の食料供給・飼料・水利を日別に再試験',28,'#d5e9e5')
r={x['scenario']:x for x in t('world-comparison.tsv')};cases=[('前回：畜産・水産・冷凍比較',5452754988,3910842719,97.138),('重点国＋近隣飼料、新水源なし',int(r['PRIORITY_TRADE_NO_NEW_SOURCE']['unmet']),int(r['PRIORITY_TRADE_NO_NEW_SOURCE']['animal_unmet_kg']),float(r['PRIORITY_TRADE_NO_NEW_SOURCE']['supply_pct'])),('さらにセラヴァの水源増設',int(r['PRIORITY_TRADE_WATER25']['unmet']),int(r['PRIORITY_TRADE_WATER25']['animal_unmet_kg']),float(r['PRIORITY_TRADE_WATER25']['supply_pct']))]
tx(45,175,'日別供給の年間未充足量（百万t）',34,b=True)
for i,(name,total,ani,pct) in enumerate(cases):
 y=240+i*190;card(40,y,1420,172);tx(65,y+10,name,31,b=True);tx(66,y+63,f'{total/1e9:.2f}百万t',37,'#b75e49',True)
 x=600;wid=830;d.rounded_rectangle((x,y+90,x+wid,y+128),radius=10,fill='#e8eeec')
 d.rounded_rectangle((x,y+90,x+wid*total/6e9,y+128),radius=10,fill='#edc7b5');d.rounded_rectangle((x,y+90,x+wid*ani/6e9,y+128),radius=10,fill='#c66b53');tx(x,y+42,f'動物性 {ani/1e9:.2f}　供給率 {pct:.2f}%',28)
tx(60,824,'新水源なし 98.05% → 水源増設 98.13%',37,'#217362',True)
card(40,895,1420,262);tx(70,914,'追加水源に対する改善量は小さい',34,b=True)
tx(70,979,'約9.45億m³/年の新水源が必要。',32,'#b45e46',True);tx(70,1035,'淡水化なら約3.78TWh/年 ＋ 管路・揚水・設備。',29);tx(70,1090,'世界の不足削減はさらに約16万t。まず新水源なし案が有力。',26)
card(40,1195,1420,350);tx(70,1218,'近隣9国の飼料供給候補（25%その他輸送枠）',32,b=True)
tx(70,1284,'年間出荷約250.44万t → 到着約239.17万t',32,'#246e62',True)
tx(70,1340,'原料別の給餌需給を確認。年間未充足は約2t（丸め・日別差）。',25)
tx(70,1395,'畜産は基準量＋地産を計画するが、飼料栄養・水源・電力は未実証。',25)
tx(70,1450,'農地2国28,675セル・77国内経路を地理条件と照合。',26)
tx(55,1610,'質量収支差0kg。実際の生産・輸送・食料100%成立ではない。',25,'#536e73')
im.save(P/'LIVS-重点国供給再設計比較.png')
