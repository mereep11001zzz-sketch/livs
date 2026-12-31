from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import csv,json
P=Path(__file__).parent;A=json.loads((P/'audit.json').read_text());S=json.loads((P/'sector-profiles.json').read_text())['sectors']
def t(n):return list(csv.DictReader((P/n).open(),delimiter='\t'))
r={x['country_id']:x for x in t('177-country-economy-candidates.tsv')}
f={x['country_id']:x for x in t('177-living-wage-and-family-support-thresholds.tsv')}
fp='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';fb='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def canvas(h,title,subtitle):
 im=Image.new('RGB',(1500,h),'#f1f5f8');d=ImageDraw.Draw(im)
 def tx(x,y,s,z=29,c='#203a49',bold=False):d.text((x,y),s,font=ImageFont.truetype(fb if bold else fp,z),fill=c)
 def card(x,y,w,h,c='#fff'):d.rounded_rectangle((x,y,x+w,y+h),radius=19,fill=c)
 d.rectangle((0,0,1500,170),fill='#17384b');tx(50,25,title,50,'white',True);tx(55,100,subtitle,28,'#d6e8ed')
 return im,d,tx,card
im,d,tx,card=canvas(1550,'LIVS｜177国の経済・暮らし','設計候補 R01　比較リン相当（法貨・為替未確定）')
for i,(big,lab) in enumerate([('2億4,500万','標準雇用目標'),('27,612','職階別賃金案'),('5,841','物価比較案')]):
 x=50+i*475;card(x,205,450,140);tx(x+23,218,big,49,'#277888',True);tx(x+23,294,lab,28)
tx(55,384,'01　国によって産業・給与・生活費が変わる',34,'#1d4057',True)
for i,c in enumerate(['N01','N03','N08','P147']):
 q=r[c];x=50+i*355;card(x,449,334,460);tx(x+18,465,q['name'],31,'#244b62',True)
 for j,k in enumerate(q['top3_worker_sectors'].split(';')):
  tx(x+17,520+j*33,S[k]['name'],22,'#526a78')
 for j,(lab,k) in enumerate([('標準月給中央値','median_monthly_wage_compare'),('給与手取り/月','net_wage_month_compare'),('基礎生活費/月','price_basket_month_compare'),('生活費後の残額/月','after_basket_month_compare')]):
  y=640+j*62;tx(x+17,y,lab,22);tx(x+17,y+25,f"{int(q[k]):,}",28,'#267c70',True)
tx(55,945,'02　単身・家族・低所得の生活も確認',34,'#1d4057',True)
card(50,1005,1400,323)
for i,(label,n) in enumerate([('賃金下位10%点・単身',64),('中央値給与・単身',0),('成人2人＋子1人・一馬力',177),('成人2人＋子1人・二馬力',0)]):
 y=1026+i*71;tx(73,y,label,25);left=610;ww=650;d.rounded_rectangle((left,y+4,left+ww,y+35),radius=8,fill='#dfecea')
 if n:d.rounded_rectangle((left,y+4,left+int(ww*n/177),y+35),radius=8,fill='#c36c58')
 tx(1280,y,f'{n}国不足',25,'#9f4e3e' if n else '#267c70',True)
tx(55,1361,'最低賃金0.45Mの旧候補では基礎生活費を満たせない（177国）',31,'#9b4d3d',True)
tx(55,1412,'単身の必要月給：各国中央値Mの 0.560〜0.781倍（仮計算）',28)
tx(55,1465,'※ 住居・食事等のかご。追加医療・学費・貯蓄・実供給は未検証。',23,'#496574')
im.save(P/'LIVS-economy-wages-prices.png')
im,d,tx,card=canvas(1600,'LIVS｜産業と財源を逆算する','設計条件の合成比較　実際の税率改定・生産・供給の成立を意味しない')
tx(55,205,'01　財源不足を税率だけで解決しない',36,'#1d4057',True)
card(50,267,1400,318)
for i,(lab,n,detail) in enumerate([('標準経済・旧税率',177,'既存の税案のまま'),('強化税パッケージ',171,'所得・VAT・法人・資産'),('税＋民間付加価値40%増＋運営費調整',74,'給与・医療・年金を削らない')]):
 y=287+i*97;tx(74,y,lab,26);tx(74,y+37,detail,22,'#596e7b')
 left=680;ww=570;d.rounded_rectangle((left,y+8,left+ww,y+43),radius=8,fill='#dfecea');d.rounded_rectangle((left,y+8,left+max(1,int(ww*n/177)),y+43),radius=8,fill='#c36c58')
 tx(1274,y,f'{n}国不足',25,'#9c493b',True)
card(50,615,1400,123,'#e1eceb');tx(75,629,'民間付加価値の不足解消閾値（税案・運営費調整条件付き）',27,'#245d58',True);tx(75,675,'167国：100%増までに閾値あり　｜　10国：上限でも不足',32,'#245d58',True)
tx(55,778,'02　食料も人口から逆算',36,'#1d4057',True)
card(50,840,1400,280)
need=547500000000
base=sum(int(x['base_22000_gross_net']) for x in t('177-food-yield-and-import-thresholds.tsv'))
produce=A['global_food_36000_net']
for i,(lab,val) in enumerate([('年間需要',need),('粗産出22,000食/人年',base),('粗産出36,000食/人年',produce)]):
 y=865+i*78;tx(75,y,lab,25);left=430;ww=int(val/produce*850);d.rounded_rectangle((left,y+7,left+ww,y+41),radius=8,fill='#4e9c85' if val>=need else '#c36c58');tx(1285,y,f'{val/1e8:,.0f}億',24,'#25596b',True)
tx(75,1083,'損失15%控除後の供給比較｜必要粗産出35,200食相当／人年',25,'#3b6473',True)
tx(55,1158,'03　世界合計が足りても各国に届くとは限らない',34,'#1d4057',True)
card(50,1220,680,190,'#fcefe9');card(755,1220,695,190,'#e3efeb')
tx(75,1237,'輸入が必要な65国',30,'#99503e',True);tx(75,1290,'1,901億食相当',42,'#99503e',True);tx(75,1360,'要：輸送・貿易許可・備蓄',26)
tx(780,1237,'潜在輸出112国',30,'#23796b',True);tx(780,1290,'2,025億食相当',42,'#23796b',True);tx(780,1360,'要：農地・水・収量・保管',26)
tx(55,1464,'6,903経済条件＋708在庫・決済の合成チェック一致',30,'#286f6a',True)
tx(55,1522,'次：実施設・生産量・物流網と財源をつなぎ、家計と制度の不足を再設計する。',25,'#46616e')
im.save(P/'LIVS-economy-fiscal-food.png')
