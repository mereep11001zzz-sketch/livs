from pathlib import Path
import csv,json,numpy as np,math
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).parent;B=P.parent
def t(n):return list(csv.DictReader((P/n).open(),delimiter='\t'))
def fn(z,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',z)
def cv(h,title,sub):
 im=Image.new('RGB',(1500,h),'#f1f5f8');d=ImageDraw.Draw(im)
 def tx(x,y,s,z=29,c='#203a49',bold=False):d.text((x,y),s,font=fn(z,bold),fill=c)
 def card(x,y,w,h,c='#fff'):d.rounded_rectangle((x,y,x+w,y+h),radius=18,fill=c)
 d.rectangle((0,0,1500,170),fill='#17384b');tx(50,25,title,48,'white',True);tx(55,105,sub,27,'#d7e8ed');return im,d,tx,card
# 8 site fine relief maps (synthetic), map slope with contour shadow. Parent-cell pixel bins fixed.
im,d,tx,card=cv(1715,'LIVS｜未成立8国の生活拠点設計','合成細地形32×32／親セル。実地形・水源・建設は未検証')
sites=t('8-site-proposals.tsv');ss={x['country_id']:x for x in t('8-distributed-district-summary.tsv')};W={x['country_id']:x for x in t('24-water-budget-sensitivity.tsv') if x['rain_mm_assumed']=='650'};I={x['country_id']:x for x in t('6-inland-disjoint-catchment-sensitivity.tsv') if x['rainfall_mm_sensitivity']=='650'};F={x['country_id']:x for x in t('16-eight-country-food-recheck.tsv') if x['scenario']=='CONDITIONAL_OPEN_TARGET'}
fine=np.load(P/'8-site-fine-terrain-candidate.npz')
R=1250;A=4*np.pi*R**2/(1500*3000)
for i,c in enumerate(sites):
 x0=50+(i%2)*710;y0=205+(i//2)*335;card(x0,y0,690,315)
 z=fine[c['country_id']].astype(float);mask=np.isfinite(z);cell=int(c['proposed_life_site']);lat=np.arcsin(1-2*(cell//3000+.5)/1500);ew=2*R*np.arcsin(np.cos(lat)*np.sin(np.pi/3000));zfill=np.where(mask,z,np.nan);gy,gx=np.gradient(zfill,A/ew*1000/32,ew*1000/32);slope=np.hypot(gx,gy)
 rgb=np.zeros((160,160,3),dtype=np.uint8);rgb[:]=[46,84,102];rgb[mask]=[176,153,119];rgb[mask&(slope<=.12)]=[209,180,104];rgb[mask&(slope<=.06)]=[123,181,153]
 q=Image.fromarray(rgb).resize((220,220),Image.Resampling.NEAREST);im.paste(q,(x0+15,y0+74));d.ellipse((x0+121,y0+180,x0+134,y0+193),fill='#f7f4e9',outline='#254555',width=3)
 co=c['country_id'];tx(x0+17,y0+13,f"{co} {c['name']}",32,'#23506a',True)
 tx(x0+255,y0+74,f"標高 {c['height_m']}m",28,'#24566b',True)
 tx(x0+255,y0+119,f"候補地区 {ss[co]['number_of_nonoverlap_districts']}箇所",26)
 tx(x0+255,y0+160,f"必要食料 {int(F[co]['annual_food_demand_t']):,}t/年",24)
 if co in I:tx(x0+255,y0+205,f"上流域 {I[co]['unique_owned_catchment_cells']}セル",25,'#277764',True);tx(x0+255,y0+245,'集水＋管路の候補',24)
 else:tx(x0+255,y0+205,f"淡水化設備 {W[co]['desal_1000m3_day_total_with_spare']}基",25,'#277764',True);tx(x0+255,y0+245,'雨水・沿岸取水の候補',24)
tx(55,1558,'緑：合成6%以下　黄：6〜12%　茶：12%超／不明　青：対象外',25)
tx(55,1606,'条件付き物流で177国の食料不足0t。輸送能力半減で4国不足、実供給未成立。',28,'#286f63',True)
tx(55,1655,'政府所在地・旧生活史地点・国境・人口は保持。',25,'#45616e')
im.save(P/'LIVS-8-sites-fine-terrain-water.png')
# N08 before/after map, crop around south core + main coast. Exact source mask and explicit proposal overlay.
im,d,tx,card=cv(1600,'LIVS｜ミナシロ南方・南凪諸島','沖縄らしい気候・生活文化を持つ国内島嶼圏の追加候補（名称も仮）')
f=np.load(B/'livs-modern-geography-r01/Hstrict-exact-geography.npz');a=np.load(B/'livs-history-society-r05/geo-source/territory.npz');own=a['territorial_index_candidate'];land=f['land'].astype(bool)
delta={int(x['cell_id']) for x in t('N08-southern-island-expansion-delta.tsv')};regs=t('N08-southern-region-candidates.tsv');islets=t('N08-fine-islet-survey-candidates.tsv')
# map view covers southwestern islands plus mainland coastline; pixels aspect follows equal area grid, not final art.
yy0,yy1=348,411;xx0,xx1=2485,2565;scale=4
def mappanel(x0,y0,proposal=False):
 sub=np.zeros((yy1-yy0,xx1-xx0,3),np.uint8);sub[:]=[42,87,111];l=land[yy0:yy1,xx0:xx1];o=own[yy0:yy1,xx0:xx1];sub[l]=[190,191,168];sub[o==8]=[111,172,146]
 if proposal:
  for u in delta:
   y,x=divmod(u,3000)
   if yy0<=y<yy1 and xx0<=x<xx1:sub[y-yy0,x-xx0]=(229,160,81)
 # wider view with nearest resizing and cell aspect preserved; map panel dimensions 540 x 620 by stretching x only for illustration.
 panel=Image.fromarray(sub).resize((610,620),Image.Resampling.NEAREST);im.paste(panel,(x0,y0));sx=610/(xx1-xx0);sy=620/(yy1-yy0)
 def xy(u):y,x=divmod(u,3000);return x0+(x-xx0+.5)*sx,y0+(y-yy0+.5)*sy
 for i,z in enumerate(regs):
  cx,cy=xy(int(z['candidate_town_cell']));d.ellipse((cx-4,cy-4,cx+4,cy+4),fill='#f4f4e5',outline='#184d51',width=2);d.line((cx,cy,cx+20,cy-13),fill='#eaf3ef',width=2);tx(cx+22,cy-27,z['island'],23,'#fff',True)
 if proposal:
  for q in islets:
   cx,cy=xy(int(q['ocean_parent_cell']));d.ellipse((cx-3,cy-3,cx+3,cy+3),fill='#fff5bf',outline='#e1b96a')
tx(57,209,'現行地図：南方3島 37セル',32,'#23506a',True);tx(770,209,'追加案B：69セル＋小島6候補',32,'#23506a',True)
mappanel(72,266,False);mappanel(780,266,True)
tx(60,910,'緑：既存ミナシロ陸地　橙：追加陸地の候補差分　黄小点：細分小島候補',26)
for i,(reg,caption) in enumerate(zip(regs,['港町・市場・病院・文化館','織物・農園・赤瓦と石垣の集落','海辺の保全・小港・観光'])):
 x=50+i*475;card(x,973,450,216);tx(x+20,990,reg['island'],32,'#246b61',True);tx(x+20,1045,f"{float(reg['candidate_area_km2']):.1f} km²",32,'#235970',True);tx(x+20,1091,f"人口候補 {int(reg['population_transfer_candidate']):,}人",25);tx(x+20,1141,caption,22)
card(50,1216,1400,178,'#e1eeea');tx(75,1233,'南方生活圏 約161.4 → 301.1 km²',42,'#246c61',True);tx(75,1303,'人口12万人をミナシロ国内から再配分。国数177・世界人口5億は変更しない。',27)
tx(55,1432,'気候・海：亜熱帯海洋性候補、サンゴ礁風の海、台風・高潮・塩害への備え',26,'#395a6d')
tx(55,1487,'文化・街：島独自の方言、赤瓦、染織、郷土食、季節祭礼、フェリーと小港',26,'#395a6d')
tx(55,1541,'追加32セルは世界開始前の設計差分。現行地図への反映・採用はまだ行っていない。',25,'#9b4e3c',True)
im.save(P/'LIVS-minashiro-southern-islands.png')
