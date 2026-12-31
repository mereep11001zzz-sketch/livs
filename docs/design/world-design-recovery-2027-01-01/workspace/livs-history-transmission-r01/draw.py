from PIL import Image,ImageDraw,ImageFont
import numpy as np,csv,json,collections as C,math
from pathlib import Path
p=Path(__file__).parent;b=p.parent
def tab(f):return list(csv.DictReader((p/f).open(),delimiter='\t'))
r=tab('259-transmission-route-diagnostics.tsv');cs=tab('259-transmission-chains.tsv');by={x['region_id']:x for x in cs};a=json.loads((p/'audit.json').read_text())
data=np.load(b/'livs-modern-geography-r01/Hstrict-exact-geography.npz');L=data['land'].astype(bool);S=data['sea'].astype(bool);h=data['z'];H,W=L.shape
f='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';fb='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def t(d,x,y,s,n=27,c='#152d40',bold=False):d.text((x,y),s,font=ImageFont.truetype(fb if bold else f,n),fill=c)
def panel(d,box):d.rounded_rectangle(box,20,fill='white')
rgb=np.zeros((H,W,3),np.uint8);rgb[:]=[190,218,235];rgb[~(L|S)]=[148,190,216]
v=np.clip(h/4000,0,1);co=np.array([229,229,208])[None,None,:]+v[:,:,None]*(np.array([140,125,114])-np.array([229,229,208]))[None,None,:];rgb[L]=co[L].astype(np.uint8)
MW,MH=1680,840;iy=np.clip(((1-np.sin(np.radians(90-(np.arange(MH)+.5)*180/MH)))*H/2).astype(int),0,H-1);ix=(np.arange(MW)*W/MW).astype(int)
im=Image.new('RGB',(1780,1330),'#f3f6fa');d=ImageDraw.Draw(im);t(d,47,24,'LIVS　259生活史の伝承経路・地理診断',45,bold=True);t(d,48,92,'現代参照点から現代政府候補地点まで。古代の道・国境・所在地を証明するものではない。',26,'#536679')
im.paste(Image.fromarray(rgb[np.ix_(iy,ix)]),(50,160))
def xy(i):
 y,x=divmod(int(i),W);return 50+(x+.5)/W*MW,160+(90-math.degrees(math.asin(1-2*(y+.5)/H)))/180*MH
ps=C.defaultdict(list)
for v in tab('route-paths.tsv'):ps[v['query_id'],v['profile']].append(int(v['cell_id']))
feed=C.defaultdict(list)
for x in tab('island-feeder-plan.tsv'):feed[x['region_id']].append(x)
sp=C.defaultdict(list)
for x in csv.DictReader((b/'livs-modern-geography-r01/sea-paths.tsv').open(),delimiter='\t'):
 if x['profile']=='open_ocean':sp[x['id']].append(int(x['cell_id']))
def line(ids,color,width):
 xy0=[xy(i) for i in ids]
 for aa,bb in zip(xy0,xy0[1:]):
  if abs(aa[0]-bb[0])<MW/2:d.line([aa,bb],fill=color,width=width)
for x in r:
 rid=x['region_id'];kind=x['shape_status']
 if kind=='mixed_grade06_plus_open_ocean_shape':
  for y in feed[rid]:
   if y['kind']=='land_feeder':line(ps[y['query_id'],'grade06'],'#216f91',2)
   else:line(sp[y['bridge_id']],'#6955a0',2)
 elif kind=='domestic_grade06_shape':line(ps[rid+'-DIRECT','grade06'],'#27829c',1)
 elif kind=='domestic_grade12_shape_only':line(ps[rid+'-DIRECT','grade12'],'#d2954b',2)
 elif kind=='domestic_land_only_shape':line(ps[rid+'-DIRECT','land_only'],'#b15e3d',2)
for x in r:
 xx,yy=xy(x['route_reference_site']);kind=x['shape_status'];color='#287995' if kind=='domestic_grade06_shape' else ('#6955a0' if kind.startswith('mixed') else ('#c97c35' if 'shape_only' in kind else '#b34c4c'))
 R=3 if kind=='domestic_grade06_shape' else 6
 d.ellipse((xx-R,yy-R,xx+R,yy+R),fill=color,outline='white',width=1)
# Mark missing T6 sites distinctly.
for x in r:
 if x['source_location_status']=='T6_unresolved_countrywide':
  xx,yy=xy(x['route_reference_site']);d.rectangle((xx-8,yy-8,xx+8,yy+8),outline='#bc4237',width=3)
t(d,55,1015,'青：国内6%陸形状229　紫：陸＋海形状6　橙：12%／陸のみ18　赤：形状未成立6　赤枠：地点未確定8',27,'#365272',True)
panel(d,(45,1080,1735,1287));t(d,70,1095,'259件 → 281経路照会 → 843条件比較',35,bold=True)
t(d,71,1154,'783形状を経路の各セル・所有領域・距離・傾斜で照合。残る8国の居住地点は未確定。',27,'#536679')
t(d,71,1206,'既存259生活史・177国・前身政体IDを保持。史料や古道の存在は未検証。',27,'#536679')
im.save(p/'LIVS-259-transmission-geography.png')
# timeline and three independent voices
im=Image.new('RGB',(1660,1175),'#f3f6fa');d=ImageDraw.Draw(im)
t(d,45,25,'生活史を史料・伝承・国家史につなぐ',43,bold=True);t(d,48,92,'259件それぞれに6種類の史料候補。記録の出所と写し、異議、受領を分離。',27,'#536679')
panel(d,(45,155,1615,465));t(d,70,170,'地域の初期生活から、前身政体側の受領まで',32,bold=True)
labels=[('初期生活の痕跡','物・口承'),('地域交流','交換記録'),('共同慣習','地区規約'),('対照史料','別当事者'),('後代の編纂','写し・比較'),('政体の受領','受領照会')]
for n,(l1,l2) in enumerate(labels):
 xx=72+n*254; d.rounded_rectangle((xx,247,xx+220,370),15,fill=['#e6edf4','#e6edf4','#e6edf4','#f4e0d3','#e2ebd7','#dbe8f4'][n]);t(d,xx+12,260,l1,26,bold=True);t(d,xx+12,310,l2,24,'#49657c')
 if n<5:t(d,xx+221,285,'→',28,'#536679',True)
t(d,73,400,'史料候補1,554、うち独立・異議候補259、編纂259、受領259。矢印は設計年代順であり、因果・実史料ではない。',26,'#52677b')
panel(d,(45,487,1615,825));t(d,70,502,'例：峠水文明圏 → オルザーンの前身「峠水諸市盟」',32,bold=True)
x=by['CV01']
def yr(y):
 y=int(y);return f'前{-y}年' if y<0 else f'{y}年'
ts=[('初期',yr(x['phase_1_year'])),('市場',yr(x['phase_2_year'])),('協約',yr(x['phase_3_year'])),('編纂案',yr(x['recension_year'])),('受領案',yr(x['receipt_year_candidate'])),('新国家案',yr(x['modern_regime_year']))]
for n,(la,y) in enumerate(ts):
 xx=72+254*n;d.rounded_rectangle((xx,574,xx+220,678),13,fill='#e5edf3');t(d,xx+15,585,la,25,bold=True);t(d,xx+15,628,y,26,'#385675',True)
t(d,72,708,'前5600・前4900・前2550は既存案を保持。1248年の前身政体成立候補以後に受領。',26,'#365272')
t(d,72,759,'1961年の工業・技術史は後代。1248年の政治制度を成立させた証拠にしない。',25,'#a6533b',True)
panel(d,(45,847,1615,1135));t(d,70,863,'例：同じ地点でも異なる史料を保持',31,bold=True)
t(d,73,927,'アラメ水峠圏：水場番・峠市の慣習案　→　1506年の受領候補',27,'#176c94',True)
t(d,73,972,'アラケ石庭圏：石工の採寸・技術記録案　→　1513年の受領候補',27,'#6955a0',True)
t(d,73,1040,'標高657mの同じ現代候補地点。広域工房設計州盟の接続候補は別記録として保持。',26,'#52677b')
im.save(p/'LIVS-transmission-evidence-timeline.png')
