from pathlib import Path
import csv,math,numpy as np,collections as C
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parent;B=P.parent
def t(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter='\t'))
def fn(n,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',n)
im=Image.new('RGB',(1500,1760),'#edf4f3');d=ImageDraw.Draw(im)
def tx(x,y,s,z=27,c='#214653',b=False):d.text((x,y),s,font=fn(z,b),fill=c)
def card(x,y,w,h):d.rounded_rectangle((x,y,x+w,y+h),radius=18,fill='white')
d.rectangle((0,0,1500,152),fill='#184a58');tx(40,22,'LIVS｜重点2国の農業・冷凍拠点',45,'white',True);tx(45,92,'既存地図・人口を維持　／　土地形状と施設の設計候補',28,'#d8e9e5')
g=np.load(B/'livs-minashiro-south-r02/N08-geography-design-r02.npz');own=g['territory'];land=g['land'].astype(bool);z=g['z'];H,W=own.shape
cell=t(P/'priority-geographic-field-envelope.tsv');hubs=t(P/'priority-hub-cold-targets.tsv');water=t(P/'priority-water-source-candidates.tsv');S={r['country_id']:r for r in t(P/'trade-investment-target/priority-country-scenario-summary.tsv') if r['case']=='TRADE25_SOURCE25'};N={r['country_id']:r for r in t(P/'trade-investment-target/priority-country-scenario-summary.tsv') if r['case']=='TRADE25_TRAINING075'}
for i,(c,idx,title) in enumerate([('N06',6,'シュンレイ'),('N03',3,'セラヴァ')]):
 yy,xx=np.where(own==idx);y0,y1=max(0,yy.min()-8),min(H,yy.max()+9);x0,x1=max(0,xx.min()-8),min(W,xx.max()+9)
 landc=land[y0:y1,x0:x1];ow=own[y0:y1,x0:x1];zz=z[y0:y1,x0:x1];mask=ow==idx
 rgb=np.zeros(mask.shape+(3,),np.uint8);rgb[:]=[39,82,101];rgb[landc]=[166,178,165]
 for j in range(3):rgb[:,:,j][mask]=np.interp(zz[mask],[0,300,1000,2500,5000],[[216,222,191],[179,198,157],[142,167,146],[153,139,116],[220,218,214]] and np.array([[216,222,191],[179,198,157],[142,167,146],[153,139,116],[220,218,214]])[:,j]).astype(np.uint8)
 for r in cell:
  if r['country_id']!=c:continue
  y,x=divmod(int(r['cell_id']),W);vals=[float(r[k]) for k in ['poultry_area_ha','retained_herd_area_ha','feed_crop_area_ha','human_food_area_ha']];choice=int(np.argmax(vals));rgb[y-y0,x-x0]=[(218,149,81),(185,166,108),(75,160,125),(114,146,186)][choice]
 py=205+i*650;tx(45,py,title+'｜'+c,36,b=True)
 # use atlas pixels (equal-area grid; illustration stretched within card preserving approx aspect)
 card(40,py+64,1420,560);w=850;h=500;im.paste(Image.fromarray(rgb).resize((w,h),Image.Resampling.NEAREST),(55,py+93))
 def pos(u):
  y,x=divmod(int(u),W);return 55+(x-x0+.5)*w/(x1-x0),py+93+(y-y0+.5)*h/(y1-y0)
 for r in hubs:
  if r['country_id']!=c:continue
  x,y=pos(r['candidate_reference_cell']);d.ellipse((x-5,y-5,x+5,y+5),fill='#f9f5e9',outline='#183647',width=2)
 for r in water:
  if r['country_id']==c and r['candidate_coastal_source_cell'] and c=='N03':
   x,y=pos(r['candidate_coastal_source_cell']);d.rectangle((x-3,y-3,x+3,y+3),fill='#f6e480',outline='#7b694c')
 r=S[c];n=N[c];tx(927,py+104,'年間地産増加候補',29,b=True);tx(927,py+154,f"{int(n['net_gain_vs_prior_kg'])/1e7:.1f}万t",43,'#226d61',True);tx(927,py+215,'新水源なし・飼料輸入条件',22)
 if c=='N03':
  tx(927,py+261,'水源増設比較',29,b=True);tx(927,py+309,f"{int(r['net_gain_vs_prior_kg'])/1e7:.1f}万t",38,'#286477',True);tx(927,py+362,'必要水 約9.45億m³/年',24,'#b0634b',True)
 else:
  tx(927,py+261,'既存畜産を維持',29,b=True);tx(927,py+310,'飼料備蓄365日',33,'#286477',True);tx(927,py+365,'新規水源の追加なし',24)
 tx(927,py+418,'ピーク農地候補',28,b=True);tx(927,py+462,f"{float(r['peak_field_area_ha'])/1e4:.1f}万ha",31)
 tx(927,py+512,'白点：既存拠点候補',23);tx(927,py+550,'黄点：沿岸水源候補',23)
tx(48,1518,'橙：新規畜産候補　茶：既存畜産　緑：飼料作物　青：人向け作物',25)
card(40,1575,1420,132);tx(65,1592,'農地は地図セルの60%上限で割当、都市用地と重ねない。',29,'#246a60',True);tx(65,1644,'地籍・水源の流量・実道路・実施設・漁業権を確定したものではない。',24)
im.save(P/'LIVS-重点国農地冷凍拠点.png')
