from pathlib import Path
import csv,numpy as np,collections as C,math
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parent;B=P.parent
def t(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter='\t'))
def fn(n,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',n)
def canvas(h,title,sub):
 im=Image.new('RGB',(1500,h),'#f1f5f4');d=ImageDraw.Draw(im)
 def tx(x,y,s,n=27,c='#244651',b=False):d.text((x,y),s,font=fn(n,b),fill=c)
 def card(x,y,w,h):d.rounded_rectangle((x,y,x+w,y+h),radius=18,fill='white')
 d.rectangle((0,0,1500,156),fill='#174957');tx(42,22,title,45,'white',True);tx(46,92,sub,28,'#d5e9e6')
 return im,d,tx,card
# Resource partition map (actual geometric screen) separate legend.
im,d,tx,card=canvas(1630,'LIVS｜畜産・漁業・養殖の供給条件','177国・5億人　／　南凪諸島を含む水域候補と生産設計')
g=np.load(B/'livs-minashiro-south-r02/N08-geography-design-r02.npz');a=np.load(P/'water-resource-survey-partition.npz');land=g['land'].astype(bool);m=a['marine_candidate']>0;l=a['lake_candidate']>0
rgb=np.zeros(land.shape+(3,),np.uint8);rgb[:]=[30,78,105];rgb[land]=[170,185,160];rgb[m]=[100,222,211];rgb[l]=[238,184,87]
tx(46,177,'海域・湖の幾何学調査候補（国境・漁業権ではない）',33,b=True);im.paste(Image.fromarray(rgb).resize((1380,500),Image.Resampling.NEAREST),(60,230))
tx(60,750,'水色：浅海候補 80,773セル　黄：湖候補 5,015セル',28)
tx(60,800,'国別の候補水域を重複なく分割。実際の魚の資源量は未確定。',25)
card(40,866,1420,352);tx(70,886,'資源の繁殖・採捕・育成を別々に追跡',35,b=True)
for i,(a,b,c) in enumerate([('畜産4プロフィール','繁殖 → 育成 → 出荷','飼料・水・労働・農地'),('漁業の資源管理','繁殖量 → 漁獲上限','禁漁期・資源保護'),('養殖の育成','種苗 → 飼料 → 収穫','水質・酸素・病気条件')]):
 x=70+i*475;tx(x,957,a,30,'#246e60',True);tx(x,1008,b,26);tx(x,1056,c,24)
tx(70,1144,'海面117国・湖23国を幾何スクリーニング。南凪の3島も個別水域候補を割当。',24)
card(40,1255,1420,295);tx(70,1272,'水産供給の条件付き比較（年間可食換算）',34,b=True)
for i,(a,b) in enumerate([('低条件','約7.84万t'),('標準感度','約32.92万t'),('高条件','約119.17万t')]):
 x=70+i*475;tx(x,1341,a,30);tx(x,1391,b,34,'#246e60',True)
tx(70,1462,'養殖は既存飼料を再配分。約1.30万tを計画、畜産約1.11万tを置き換える。',24)
tx(55,1580,'水域の調査候補・合成資源量。物理的な生態系と実際の漁獲能力の成立は未検証。',23)
im.save(P/'LIVS-畜産水産資源設計.png')
# Cold comparison
rows={r['scenario']:r for r in t(P/'all-cold-daily-comparison.tsv')};best=rows['COLD_70_WILD_HIGH'];baseline=7532032363
im,d,tx,card=canvas(1670,'LIVS｜動物性食料と冷凍供給の比較','日別365日×2世界年、年間需要190.53百万t。設計条件試験')
sc=[('前回の最良比較',baseline,6032495069),('冷凍30%条件',int(rows['COLD_30_CURRENT']['unmet']),int(rows['COLD_30_CURRENT']['animal_unmet_kg'])),('冷凍70%条件',int(rows['COLD_70_CURRENT']['unmet']),int(rows['COLD_70_CURRENT']['animal_unmet_kg'])),('70%＋標準水産',int(rows['COLD_70_WILD_SCREEN']['unmet']),int(rows['COLD_70_WILD_SCREEN']['animal_unmet_kg'])),('70%＋高水産・冷凍能力',int(best['unmet']),int(best['animal_unmet_kg']))]
tx(50,177,'年間未充足量（百万t）',34,b=True);tx(900,182,'赤：動物性　薄橙：その他',27)
for i,(name,tot,animal) in enumerate(sc):
 y=235+i*145;card(40,y,1420,130);tx(66,y+12,name,29,'#255d66',True);tx(68,y+62,f'{tot/1e9:.2f}百万t',34,'#b75b45',True)
 x=570;width=850;d.rounded_rectangle((x,y+64,x+width,y+100),radius=9,fill='#e8eeeb');d.rounded_rectangle((x,y+64,x+width*tot/8e9,y+100),radius=9,fill='#edc7b5');d.rounded_rectangle((x,y+64,x+width*animal/8e9,y+100),radius=9,fill='#c66b52')
 tx(x,y+12,f'動物性 {animal/1e9:.2f}　合計 {tot/1e9:.2f}',26)
tx(62,1005,'最良比較：食料供給率 97.14%（条件付き）',39,'#216f61',True)
card(40,1075,1420,246);tx(70,1095,'不足541? → 545万t。まだ供給100%ではない。',30,'#b75b45',True)
# restore accurate statement by drawing over title in white
d.rectangle((55,1085,1440,1140),fill='white');tx(70,1095,'不足約545万t、うち動物性約391万t。',33,'#b75b45',True)
tx(70,1160,'N06 シュンレイ 約160万t、N03 セラヴァ 約120万tの動物性不足。',26)
tx(70,1210,'冷凍・倉庫・輸送の年間追加エネルギー感度 約2.94TWh。',26)
card(40,1355,1420,216);tx(70,1375,'もう一つの課題：飼料は重量だけでは成立しない',32,b=True)
tx(70,1437,'穀物だけでなく、粗飼料・たんぱく原料・油脂・ミネラルが必要。',26)
tx(70,1488,'仮配合では追加約621万haの年間収穫面積相当が必要。実在は未成立。',26)
tx(55,1610,'全ケース質量差0kg。気候、飼料栄養、漁業資源、電源、実ゲームは未検証。',23)
im.save(P/'LIVS-冷凍供給比較.png')
