from PIL import Image,ImageDraw,ImageFont
import numpy as np,csv,json,math,collections as C
from pathlib import Path
p=Path(__file__).parent;b=p.parent
def table(f):return list(csv.DictReader((p/f).open(),delimiter='\t'))
g=list(csv.DictReader((b/'livs-history-society-r05/geo-177-crosswalk.tsv').open(),delimiter='\t'))
t0=np.load(b/'livs-history-society-r05/geo-source/territory.npz')['territorial_index_candidate'];a=np.load(b/'livs-modern-geography-r01/Hstrict-exact-geography.npz');land=a['land'].astype(bool);sea=a['sea'].astype(bool);z=a['z'];H,W=land.shape
f='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';fb='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def t(d,x,y,s,n=27,c='#152d40',bold=False):d.text((x,y),s,font=ImageFont.truetype(fb if bold else f,n),fill=c)
def panel(d,box):d.rounded_rectangle(box,20,fill='white')
regions=table('177-region-ledger.tsv');r32=table('32-region-proposals.tsv')
col={'C1':(111,153,205),'C2':(142,184,130),'C3':(217,157,91),'C4':(182,149,201),'C5':(218,125,135),'C6':(80,172,172)}
by={x['country_id']:x for x in regions}
rgb=np.zeros((H,W,3),np.uint8);rgb[:]=[195,220,235];rgb[land]=[221,225,219];rgb[~(land|sea)]=[149,190,216]
for x in g:rgb[t0==int(x['stable_grid_index'])]=col[by[x['country_id']]['proposed_label'][:2]]
MW,MH=1680,840;iy=np.clip(((1-np.sin(np.radians(90-(np.arange(MH)+.5)*180/MH)))*H/2).astype(int),0,H-1);ix=(np.arange(MW)*W/MW).astype(int)
im=Image.new('RGB',(1790,1250),'#f3f6fa');d=ImageDraw.Draw(im);t(d,48,25,'LIVS　177国の地理地域区分案',46,bold=True);t(d,48,92,'32国に地域ラベル・島嶼／海域の区分を付与。145国の既存地域ラベルを保存。',27,'#536679')
im.paste(Image.fromarray(rgb[np.ix_(iy,ix)]),(55,160))
for x in r32:
 px=55+(float(x['lon'])+180)/360*MW;py=160+(90-float(x['lat']))/180*MH
 d.ellipse((px-7,py-7,px+7,py+7),fill='#1a324a',outline='white',width=2)
n=C.Counter(x['proposed_region_base'] for x in r32)
for k in range(6):
 x=60+k*285;y=1014;cc=f'C{k+1}';d.rounded_rectangle((x,y+10,x+26,y+36),5,fill=col[cc]);t(d,x+36,y,f'{cc} +{n[cc]}国',27,bold=True)
panel(d,(45,1080,1740,1215));t(d,69,1093,'● 追加32国　　地域所属候補は全177国分　　RF所属の変更は0件',34,bold=True);t(d,70,1156,'近接地理・物理島・海域の地域分類と、国家主権および国際フォーラム所属を分離。',26,'#52677b')
im.save(p/'LIVS-177-region-classification.png')
# Five-country zoom at actual grid resolution.
cases=table('5-government-final-design-candidates.tsv');paths=table('5-government-final-paths.tsv')
ids=np.flatnonzero(np.isin(t0,[175,176,177,178,179]).ravel());yy,xx=np.divmod(ids,W);y0,y1=max(0,int(yy.min())-9),min(H,int(yy.max())+10);x0,x1=max(0,int(xx.min())-12),min(W,int(xx.max())+13)
sl=(slice(y0,y1),slice(x0,x1));base=np.zeros(z[sl].shape+(3,),np.uint8);base[:]=[195,220,235];base[land[sl]]=[222,224,203];base[~(land[sl]|sea[sl])]=[137,189,216]
cs={175:(87,154,117),176:(228,163,73),177:(117,148,203),178:(193,107,150),179:(151,133,191)}
for k,c in cs.items():base[t0[sl]==k]=c
im=Image.new('RGB',(1800,1190),'#f3f6fa');d=ImageDraw.Draw(im);t(d,45,22,'5国の政府所在地：最終設計候補',45,bold=True);t(d,48,84,'旧座標・近接候補・市場／沿岸の経路比較を実施。政府名は維持。',28,'#536679')
panel(d,(42,145,1040,1020));im0=Image.fromarray(base);s=min(950/im0.width,825/im0.height);im0=im0.resize((int(im0.width*s),int(im0.height*s)),Image.Resampling.NEAREST);X=65+(950-im0.width)//2;Y=165+(825-im0.height)//2;im.paste(im0,(X,Y))
def point(i):
 y,x=divmod(int(i),W);return X+(x-x0+.5)*s,Y+(y-y0+.5)*s
ps=C.defaultdict(list)
for x in paths:ps[x['country_id'],x['target']].append(point(x['cell_id']))
for pts in ps.values():
 if len(pts)>1:d.line(pts,fill='white',width=6);d.line(pts,fill='#1b4559',width=3)
for x in cases:
 old=point(x['old_cell']);new=point(x['proposed_cell']);ma=point(x['market_cell'])
 d.ellipse((old[0]-9,old[1]-9,old[0]+9,old[1]+9),outline='#bb3f38',width=3);d.rectangle((new[0]-6,new[1]-6,new[0]+6,new[1]+6),fill='#193c54',outline='white',width=2);d.ellipse((ma[0]-5,ma[1]-5,ma[0]+5,ma[1]+5),fill='#1b8669',outline='white',width=2)
 if x['coast_cell']:
  q=point(x['coast_cell']);d.polygon([(q[0],q[1]-7),(q[0]-7,q[1]+6),(q[0]+7,q[1]+6)],fill='#0b6b9a',outline='white')
panel(d,(1060,145,1755,1020));t(d,1087,163,'推奨地点：5国',33,bold=True)
for n,x in enumerate(cases):
 y=220+n*154;k=175+n;d.rounded_rectangle((1085,y+8,1115,y+37),5,fill=cs[k]);t(d,1127,y,x['name']+' / '+x['government_seat_name'],29,bold=True)
 t(d,1087,y+48,f"移動 {float(x['shift_km']):.2f}km  標高 {x['height_m']}m",25,'#365272')
 t(d,1087,y+86,f"市場 {float(x['to_market_km']):.2f}km  "+(f"沿岸 {float(x['to_coast_km']):.2f}km" if x['to_coast_km'] else '沿岸なし'),25,'#365272')
t(d,50,1045,'○ 旧地点　■ 推奨政府地点　● 市場候補　▲ 沿岸候補　線：国内4近傍経路（6%以下）',26,'#34536a',True)
t(d,50,1100,'全5地点T6条件／9経路形状あり。実道路・港・都市人口収容・給水は未確定。',27,'#536679')
im.save(p/'LIVS-5-government-seats.png')
# Review panel for 14.
life=table('14-life-site-resolution.tsv');diag=table('8-unresolved-conditions.tsv');extended=table('14-extended-check.tsv');byl={x['country_id']:x for x in life}
im=Image.new('RGB',(1650,1190),'#f3f6fa');d=ImageDraw.Draw(im)
t(d,48,26,'14地点条件の再照合',45,bold=True);t(d,49,93,'沿岸候補は残し、別の生業・生活拠点候補を追加する。',28,'#536679')
panel(d,(45,155,1605,530));t(d,70,169,'6国：T6候補地点を確保',34,'#176c94',True)
for n,x in enumerate([x for x in life if x['path_found']=='True']+ [byl['P108']]):
 y=236+(n%3)*84;xx=75+(n//3)*765
 km=extended[0]['route_km'] if x['country_id']=='P108' else x['path_km']
 t(d,xx,y,x['name'],28,bold=True);t(d,xx,y+40,f"候補経路 {float(km):.2f}km／国内経路あり",24,'#365272')
panel(d,(45,551,1605,1064));t(d,70,565,'8国：T6地点なし。緩和条件は別の診断',34,'#a6533b',True)
for n,x in enumerate(diag):
 y=632+(n%4)*95;xx=75+(n//4)*765
 label={'T6_adj10':'近傍集水10条件','grade12_adj20':'傾斜12%条件','height3000':'標高3000m条件'}[x['diagnostic_profile']]
 t(d,xx,y,x['name'],27,bold=True);t(d,xx,y+40,label+f"：{x['diagnostic_count']}地点（未採用）",23,'#536679')
t(d,50,1100,'全177国のうち169国にT6候補。残り8国は物理気候・細地形・水源確認が必要。',27,'#536679')
im.save(p/'LIVS-14-life-site-conditions.png')
