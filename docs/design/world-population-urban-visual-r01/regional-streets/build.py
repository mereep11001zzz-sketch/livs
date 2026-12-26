import os
os.environ['MPLCONFIGDIR']='/tmp/livs-w104-regional-streets/mpl'
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle, Polygon, Circle, FancyArrowPatch
import numpy as np, json, pathlib, gzip, math
from PIL import Image,ImageOps,ImageDraw
OUT=pathlib.Path(__file__).parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False,'font.size':9})
C={'housing':'#B9A3D3','market':'#E3B56C','school':'#82B5B6','clinic':'#CA8D92','work':'#9CACC0','public':'#C5D3A8','road':'#9DA4A5','walk':'#E4DDD1','water':'#8EBBD1','tree':'#8BAB86','terrain':'#E8E1D1','stroke':'#37494D','route':'#007D86','ramp':'#CE8753'}
lab={'housing':'住宅','market':'商店','school':'学校','clinic':'診療所','work':'職場'}
def b(id,type,x,y,w,d,h,roof='flat'): return {'id':id,'type':type,'x':x,'y':y,'w':w,'d':d,'height':h,'roof':roof,'entry':(x+w/2,y if y>50 else y+d)}
configs={
'N15':{'name':'アデルム','country':'リビア地理 ＋ エジプト水利を補助参照','typology':'乾燥地の中庭と日陰の通り','natural':'国域比較：水不足潜在77.1%／降水451mm（モデル区間合計）','terrain_note':'平坦な乾燥地を仮定。河川や取水を確定せず、日射・水源・給水維持を検証。','climate':'日陰・断熱／水の保管・計量／路地と公共空間','flags':['暑熱対策の庇と風の通る中庭','給水設備と医療・学校を別機能として接続','外壁・屋上・庇は地域材料の強度を確認'],'build':[b('H1','housing',7,57,25,23,8),b('M1','market',37,57,23,18,5),b('C1','clinic',67,57,21,18,5),b('W1','work',96,57,17,18,6),b('S1','school',8,12,32,20,7),b('H2','housing',75,11,34,21,8)],'park':(45,12,24,20),'public_label':'日陰の広場','trees':[(48,15),(65,27),(3,57),(3,70),(116,56)],'ground':'dry'},
'N18':{'name':'ムヴァリ','country':'コンゴ民主共和国地理 ＋ 流域都市の補助参照','typology':'熱帯・水辺と通風する街区','natural':'国域比較：降水2154mm／森林潜在98.9%（潜在値）','terrain_note':'水辺の低地仮定。水位・浸水範囲は未計算で、道路面より床上げ+0.3m程度のみ比較候補。','climate':'強雨／排水と保全帯／軒下・床上げと通風','flags':['役割を区別した屋根付き歩行動線','水辺の植生帯と排水により生活空間を分離','木材・コンクリート等の個別材料を検証'],'build':[b('H1','housing',6,58,25,20,9,'gable'),b('M1','market',39,58,17,16,5,'gable'),b('S1','school',65,58,25,20,7,'gable'),b('W1','work',97,58,17,20,6,'gable'),b('C1','clinic',8,20,26,11,5,'gable'),b('H2','housing',77,19,32,12,8,'gable')],'park':(43,19,23,11),'public_label':'屋根付き広場','trees':[(4,16),(38,15),(67,16),(113,16),(32,80),(91,80)],'ground':'wet'},
'N21':{'name':'アーヴェリア','country':'米国地理 ＋ 河川・平原連邦都市の補助参照','typology':'中密度都市・交通と公共の通り','natural':'国域比較：標高15–4474m／降水692mm（粗格子候補）','terrain_note':'平坦な中密度都市の仮定。国域全体の気候や街路を同一にしない。','climate':'日照・積雪季候補／多交通手段／都市樹木と雨水','flags':['住居・食品市場・職場の歩行と裏方物流を分離','バス停と横断、公共広場を接続（自転車交差未検証）','中層の外部避難・設備・採光を別途検証'],'build':[b('H1','housing',5,57,27,23,16),b('M1','market',38,57,23,23,8),b('C1','clinic',66,57,21,21,9),b('W1','work',95,57,19,24,14),b('S1','school',5,9,31,23,10),b('H2','housing',78,9,36,23,18)],'park':(42,10,28,22),'public_label':'公共広場','trees':[(45,13),(67,30),(3,57),(35,83),(90,83),(115,34)],'ground':'urban'},
'N25':{'name':'ケルナヤ','country':'ペルー地理 ＋ エクアドル高地を補助参照','typology':'斜面の段状住宅・谷の生活路','natural':'国域比較：標高18–5055m／降水2617mm（粗格子候補）','terrain_note':'山間斜面の仮定。実都市標高とは別。上下1.2mゆるい斜面+局所テラス比較。','climate':'斜度／段状敷地／雨と温度差／眺望','flags':['谷の階段と連続した緩斜路を区別','擁壁・排水・建物の床高を同じ地形から設計','学校・市場・診療所の到達と標高を個別測定'],'build':[b('H1','housing',5,59,27,19,7,'gable'),b('M1','market',38,59,23,17,6,'gable'),b('C1','clinic',66,59,21,19,5,'gable'),b('W1','work',94,59,20,19,7,'gable'),b('S1','school',8,10,32,21,7,'gable'),b('H2','housing',77,10,34,21,7,'gable')],'park':(46,12,24,18),'public_label':'段状の広場','trees':[(43,12),(71,30),(3,61),(115,69)],'ground':'hill'},
'N28':{'name':'オルメイラ','country':'オーストラリア地理 ＋ 水供給・地域設備を補助参照','typology':'乾燥沿岸・分散供給の低中層街区','natural':'国域比較：水不足潜在55.7%／降水549mm（モデル区間合計）','terrain_note':'温帯沿岸に近い仮の低地。海岸線・水源・雨水貯留容量は未確定。','climate':'日射／屋上太陽光の可能性／浸透・水と電力管理','flags':['雨水貯留・公共供給を別資源として管理','設備保守車と歩行者を分け、住居アクセスを確保','地域の水と電力・断熱・自然管理を連動'],'build':[b('H1','housing',5,58,26,20,7,'gable'),b('M1','market',39,58,22,18,5),b('C1','clinic',69,58,20,18,5),b('W1','work',97,58,17,20,6),b('S1','school',8,11,33,21,7,'gable'),b('H2','housing',78,12,33,20,10,'gable')],'park':(47,11,25,20),'public_label':'緑地と貯留候補','trees':[(49,14),(69,28),(3,58),(34,80),(116,76)],'ground':'coast'}
}
# Distinct regional functional fixtures. Dimensions in comparison coordinate system, not actual infrastructure.
FEATURES={
'N15':[
 {'kind':'canopy','box':[36,54.2,25,2.4],'label':'日射庇','height':3.0},
 {'kind':'canopy','box':[44,15,24,11],'label':'中庭の庇','height':3.0},
 {'kind':'tank','box':[97,78,7,5],'label':'貯水','height':2.2},
 {'kind':'water_channel','box':[83,81,12,2],'label':'集水経路','height':0.0}],
'N18':[
 {'kind':'deck','box':[7,31,103,2.3],'label':'高床の接続','height':0.30},
 {'kind':'canopy','box':[43,19,23,11],'label':'雨天広場','height':3.5},
 {'kind':'water_channel','box':[0,13.0,120,1.8],'label':'排水・植生帯','height':0.0},
 {'kind':'canopy','box':[38,55.5,19,2.5],'label':'軒下','height':3.0}],
'N21':[
 {'kind':'bus','box':[85,50,14,2.2],'label':'乗降候補','height':2.8},
 {'kind':'cycle','box':[0,35,120,1.5],'label':'自転車帯候補','height':0},
 {'kind':'canopy','box':[42,10,14,15],'label':'公共施設前休息','height':3.2},
 {'kind':'loading','box':[95,81.5,19,5],'label':'裏方荷捌き','height':0}],
'N25':[
 {'kind':'retaining','box':[5,78,28,.75],'label':'低い擁壁','height':0.7},
 {'kind':'retaining','box':[7,9.2,34,.75],'label':'テラス端','height':0.7},
 {'kind':'retaining','box':[46,11.2,24,.75],'label':'段状広場境界','height':0.7},
 {'kind':'terrace','box':[46,12,24,7],'label':'下段休息','height':0.6}],
'N28':[
 {'kind':'tank','box':[100,79,10,5],'label':'貯留候補','height':2.2},
 {'kind':'water_channel','box':[0,32.4,22,1.2],'label':'浸透帯候補','height':0},
 {'kind':'water_channel','box':[27,32.4,30,1.2],'label':'浸透帯候補','height':0},
 {'kind':'water_channel','box':[62,32.4,30,1.2],'label':'浸透帯候補','height':0},
 {'kind':'water_channel','box':[97,32.4,23,1.2],'label':'浸透帯候補','height':0},
 {'kind':'canopy','box':[48,12,14,8],'label':'日陰と休息','height':3.2},
 {'kind':'solar','box':[98,60,12,10],'label':'屋上発電候補','height':0.15,'host':'W1'}]}
for cid,c in configs.items():c['regional_features_candidate']=FEATURES[cid]
def z(c,y):
 if c['ground']=='hill':
  return min(1.2,max(-1.2,(y-50)*0.04 if y>=50 else (y-40)*0.04 if y<=40 else 0))
 if c['ground']=='wet':
  return 0.3*min(1,max(0,(37-y)/6)) if y>=16 and y<37 else (0 if y>=37 else -0.3 if y<=11 else -0.3+(y-11)*0.12)
 return 0.0
# Path graph: main promenades at y37 and y53, crosswalk x60 (both sides).
# Each building entrance links via a perpendicular path. Width 2m assumed clear; accessible criteria only project targets.
for cid,c in configs.items():
 c['footprint_m']=[120,90]
 c['road_y']=[40,50]
 c['walk_y']=[[35,40],[50,55]]
 c['accessible_route_width_m']=2.0
 c['grade_target_max_pct']=5.0
 c['crosswalk_x']=60
 c['road_class_candidate']='local public mixed street; no exact road/traffic capacity inferred'
 routes=[{'id':'walk_n','points':[(0,53),(120,53)]},{'id':'walk_s','points':[(0,37),(120,37)]},{'id':'crosswalk','points':[(60,37),(60,53)]}]
 for v in c['build']:
  x,y=v['entry'];routes.append({'id':v['id'],'points':[(x,53 if y>50 else 37),(x,y)]})
 px,py,pw,pd=c['park'];routes.append({'id':'public_space','points':[(px+pw/2,37),(px+pw/2,py+pd)]})
 c['route_graph_candidate']=routes
 c['country_id']=cid
 c['formal_adoption']=False
 c['actual_location']=None
 c['actual_capacity']=None
 c['actual_liv_count']=None
 checks=[]
# render original diagrams
def rect(ax,x,y,w,h,fc,ec=C['stroke'],lw=.7,alpha=1,**kw): ax.add_patch(Rectangle((x,y),w,h,fc=fc,ec=ec,lw=lw,alpha=alpha,**kw))
def label(ax,x,y,t,fs=8,**kw): ax.text(x,y,t,fontsize=fs,ha='center',va='center',color='#243A3F',**kw)
def dimension(ax,x,y,w,t):
 ax.plot([x,x+w],[y,y],color=C['stroke'],lw=.9);ax.plot([x,x],[y-.8,y+.8],color=C['stroke'],lw=.8);ax.plot([x+w,x+w],[y-.8,y+.8],color=C['stroke'],lw=.8);label(ax,x+w/2,y-2.2,t,7)
def plan(ax,c):
 rect(ax,0,0,120,90,C['terrain'],lw=1.1)
 if c['ground']=='wet':
  rect(ax,0,0,120,11,C['water'],ec='none');rect(ax,0,11,120,5,'#B7D0AC',ec='none')
  label(ax,60,5,'仮の水面・水位未計算',8)
 elif c['ground']=='hill':
  for y0 in (10,20,30,58,68,78):
   ax.plot([0,120],[y0,y0],ls=':',lw=.8,color='#B4A180')
  ax.annotate('',xy=(117,88),xytext=(117,79),arrowprops={'arrowstyle':'->','color':'#735D40'}); label(ax,113,87,'北高',6)
 rect(ax,0,35,120,5,C['walk'])
 rect(ax,0,40,120,10,C['road'])
 rect(ax,0,50,120,5,C['walk'])
 ax.plot([0,120],[45,45],color='white',ls=(0,(4,5)),lw=1)
 for x in np.arange(57,63,.95):rect(ax,x,40,.5,10,'#EEECE5',ec='none',lw=0)
 for x,y in c['trees']:
  ax.add_patch(Circle((x,y),1.65,fc=C['tree'],ec='#738B6A',lw=.6))
 rect(ax,*c['park'],C['public'])
 label(ax,c['park'][0]+c['park'][2]/2,c['park'][1]+c['park'][3]/2,c['public_label'],7)
 for feature in c['regional_features_candidate']:
  x,y,w,h=feature['box'];k=feature['kind']
  col={'canopy':'#DBCA9B','deck':'#B7AA90','tank':'#8BB8CF','water_channel':'#A3C7CB','bus':'#C7B5D6','cycle':'#DFC884','retaining':'#A39485','terrace':'#BCA992','loading':'#C0C5CA','solar':'#6D8FA8'}[k]
  if k!='solar':
   rect(ax,x,y,w,h,col,ec='#857F71',lw=.6,alpha=.8,hatch='/' if k=='canopy' else None)
   if h>=3 and k not in ('canopy','terrace') and w>=5: label(ax,x+w/2,y+h/2,feature['label'],6)
 for v in c['build']:
  rect(ax,v['x'],v['y'],v['w'],v['d'],C[v['type']],lw=1.0)
  if v['roof']=='gable':
   ax.plot([v['x']+1,v['x']+v['w']-1],[v['y']+v['d']-.8]*2,color='#536264',lw=.6)
  label(ax,v['x']+v['w']/2,v['y']+v['d']/2,lab[v['type']]+' '+v['id'],8,fontweight='bold')
  label(ax,v['x']+v['w']/2,v['y']+v['d']/2-4,f"{v['w']}×{v['d']}m",7)
 for q in c['route_graph_candidate']:
  pts=np.array(q['points']); ax.plot(pts[:,0],pts[:,1],color=C['route'],lw=1.7,ls='--',solid_capstyle='round')
  if q['id'] not in ('walk_n','walk_s','crosswalk'):
   ax.plot(pts[-1,0],pts[-1,1],marker='o',markersize=3,color=C['route'])
 dimension(ax,0,-3,120,'120m')
 ax.plot([124,124],[0,90],color=C['stroke'],lw=.7);ax.plot([123,125],[0,0],color=C['stroke'],lw=.7);ax.plot([123,125],[90,90],color=C['stroke'],lw=.7)
 ax.text(127,45,'90m',rotation=90,ha='center',va='center',fontsize=7,color=C['stroke'])
 ax.set_xlim(-2,130);ax.set_ylim(-8,94);ax.set_aspect('equal');ax.axis('off')
 ax.set_title('01　平面・機能配置（120×90m・各国同じ比較枠）',loc='left',fontsize=11,fontweight='bold',pad=8)
def modcolor(h,f):
 from matplotlib.colors import to_rgb
 return tuple(max(0,min(1,x*f)) for x in to_rgb(h))
def iso(ax,c):
 def P(x,y,z0):return np.array([(x-y)*.75,(x+y)*.34+z0])
 def face(verts,fc,edge='#69787A',lw=.5):
  ax.add_patch(Polygon([P(*a) for a in verts],closed=True,fc=fc,ec=edge,lw=lw,joinstyle='round'))
 def slab(x,y,w,d,fc,zz=0):
  face([(x,y,zz),(x+w,y,zz),(x+w,y+d,zz),(x,y+d,zz)],fc,edge='#B0AD9F',lw=.3)
 # terrain plane (height samples do not represent full terrain model)
 for yy in range(0,90,3):
  fc=C['water'] if c['ground']=='wet' and yy<11 else ('#B7D0AC' if c['ground']=='wet' and yy<16 else C['terrain'])
  face([(0,yy,z(c,yy)),(120,yy,z(c,yy)),(120,yy+3,z(c,yy+3)),(0,yy+3,z(c,yy+3))],fc,edge=fc,lw=.1)
 slab(0,40,120,10,C['road'])
 slab(0,35,120,5,C['walk'])
 slab(0,50,120,5,C['walk'])
 slab(*c['park'],C['public'],zz=z(c,c['park'][1]+c['park'][3]))
 for xx in np.arange(57,63,1.2):slab(xx,40,0.6,10,'#F5F0E5',zz=.04)
 for f in c['regional_features_candidate']:
  if f['kind'] in ('water_channel','cycle','loading','deck','retaining','terrace'):
   x,y,w,d=f['box'];co={'water_channel':'#88B4B8','cycle':'#CEB66B','loading':'#A8AEB3','deck':'#BCA88A','retaining':'#9C8B7C','terrace':'#C4B59A'}[f['kind']]
   lev=z(c,y+d/2);h=f['height']
   slab(x,y,w,d,co,lev+h)
   if h:
    face([(x,y,lev),(x+w,y,lev),(x+w,y,lev+h),(x,y,lev+h)],modcolor(co,.8))
    face([(x,y,lev),(x,y+d,lev),(x,y+d,lev+h),(x,y,lev+h)],modcolor(co,.67))
 for x,y in c['trees']:
  a=P(x,y,z(c,y)+1.0);ax.plot([a[0],a[0]],[a[1]-1,a[1]+1],color='#806F53',lw=1.1);ax.add_patch(Circle((a[0],a[1]+1.7),1.9,fc=C['tree'],ec='#738B6A',lw=.5))
 for v in sorted(c['build'],key=lambda q:q['x']+q['y'],reverse=True):
  x,y,w,d,h=(v[k] for k in ['x','y','w','d','height']);lev=z(c,v['entry'][1]);co=C[v['type']]
  # pad and building volumes via original cuboids, not 3D render or style adoption
  slab(x,y,w,d,co,lev)
  face([(x,y,lev),(x+w,y,lev),(x+w,y,lev+h),(x,y,lev+h)],modcolor(co,.86))
  face([(x,y,lev),(x,y+d,lev),(x,y+d,lev+h),(x,y,lev+h)],modcolor(co,.70))
  face([(x,y,lev+h),(x+w,y,lev+h),(x+w,y+d,lev+h),(x,y+d,lev+h)],modcolor(co,1.17))
  if v['roof']=='gable':
   k=1.5
   face([(x,y,lev+h),(x+w,y,lev+h),(x+w,y+d/2,lev+h+k),(x,y+d/2,lev+h+k)],modcolor(co,1.16))
   face([(x,y+d,lev+h),(x+w,y+d,lev+h),(x+w,y+d/2,lev+h+k),(x,y+d/2,lev+h+k)],modcolor(co,.93))
  elif c['ground']=='dry':
   face([(x-1,y,lev+h+.02),(x+w+1,y,lev+h+.02),(x+w+1,y+2,lev+h+.02),(x-1,y+2,lev+h+.02)],'#D6C5A2')
  # windows abstract as repeated dark openings, no protected facade
  nf=max(1,int(h/3.3));cols=max(2,int(w/5))
  for i in range(nf):
   for j in range(cols):
    xx=x+1+j*(w-2)/cols;zz=lev+1+i*(h-1)/nf;ww=min(2.2,w/cols*.42)
    face([(xx,y-.01,zz),(xx+ww,y-.01,zz),(xx+ww,y-.01,zz+1.1),(xx,y-.01,zz+1.1)],'#647573',edge='#647573',lw=.1)
  a=P(x+w/2,y+d/2,lev+h+(1.5 if v['roof']=='gable' else 0)+1.4)
  ax.text(a[0],a[1],v['id'],fontsize=7,ha='center',va='bottom',color='#27373A',fontweight='bold')
 for f in c['regional_features_candidate']:
  if f['kind'] in ('canopy','bus','tank','solar'):
   x,y,w,d=f['box'];lev=z(c,y);h=f['height'];k=f['kind']
   co={'canopy':'#D9C395','bus':'#B8AACC','tank':'#8BB8CF','solar':'#587890'}[k]
   if k=='solar':
    host=next(q for q in c['build'] if q['id']==f['host']);lev=z(c,host['entry'][1])+host['height']+0.10
    slab(x,y,w,d,co,lev+h)
    for u in np.arange(x+2,x+w,2):
     a,b0=P(u,y,lev+h+.02),P(u,y+d,lev+h+.02);ax.plot([a[0],b0[0]],[a[1],b0[1]],color='#9CB4BD',lw=.6)
   elif k=='tank':
    face([(x,y,lev),(x+w,y,lev),(x+w,y,lev+h),(x,y,lev+h)],modcolor(co,.76))
    face([(x,y,lev),(x,y+d,lev),(x,y+d,lev+h),(x,y,lev+h)],modcolor(co,.62));slab(x,y,w,d,co,lev+h)
   else:
    for xx in [x,x+w]:
     for yy in [y,y+d]:
      a,b0=P(xx,yy,lev),P(xx,yy,lev+h);ax.plot([a[0],b0[0]],[a[1],b0[1]],color='#847E6E',lw=.6)
    slab(x,y,w,d,co,lev+h)
 # shaded comparison/fixture only, same oblique projection
 ax.set_xlim(-72,94);ax.set_ylim(-4,93);ax.set_aspect('equal');ax.axis('off');ax.set_title('02　量感・用途（同一縮尺・斜投影模式図）',loc='left',fontsize=11,fontweight='bold',pad=8)
def section(ax,c):
 # Long section along y through first housing and south school, x=19m; dashed pads and route level.
 yy=np.linspace(0,90,200);zz=np.array([z(c,y) for y in yy])
 ax.fill_between(yy,zz,-3,color='#D8CEB7');ax.plot(yy,zz,color='#9B876D',lw=1.1)
 ax.add_patch(Rectangle((35,-.08),5,.18,fc=C['walk'],ec='none'))
 ax.add_patch(Rectangle((40,-.08),10,.18,fc=C['road'],ec='none'))
 ax.add_patch(Rectangle((50,-.08),5,.18,fc=C['walk'],ec='none'))
 for v in c['build']:
  if v['x']<=19<=v['x']+v['w']:
   lev=z(c,v['entry'][1]);h=v['height'];co=C[v['type']]
   gymin=min(z(c,v['y']),z(c,v['y']+v['d']))
   if gymin<lev-.02: rect(ax,v['y'],gymin,v['d'],lev-gymin,'#A69883',ec='#736758',lw=.5)
   rect(ax,v['y'],lev,v['d'],h,co)
   ax.plot([v['y'],v['y']+v['d']],[lev,lev],lw=.8,color='#736758',ls='--')
   if v['roof']=='gable':
    ax.add_patch(Polygon([(v['y'],lev+h),(v['y']+v['d']/2,lev+h+1.5),(v['y']+v['d'],lev+h)],fc=modcolor(co,.86),ec=C['stroke'],lw=.5))
   label(ax,v['y']+v['d']/2,lev+h/2,lab[v['type']]+'\n'+str(h)+'m',8,fontweight='bold')
 if c['ground']=='wet':
  ax.add_patch(Rectangle((0,-.35),11,.35,fc=C['water'],ec='none'))
  ax.plot([0,11],[-.05,-.05],color='#548EAD',lw=1.8,ls='--')
  label(ax,6,1.0,'仮水面',7)
 ax.plot([35,35],[0,1.7],color='#3F5355',lw=1.3);ax.plot([35],[1.9],marker='o',markersize=3,color='#3F5355');label(ax,33,2.9,'尺度1.8m',7)
 ax.set_ylim(-3,20);ax.set_xlim(0,90);ax.set_aspect('equal');ax.spines[['top','right']].set_visible(False);ax.set_xlabel('南→北 m');ax.set_ylabel('高さ m')
 ax.set_xticks([0,10,20,30,40,50,60,70,80,90]);ax.set_yticks([0,5,10,15,20]);ax.grid(axis='y',alpha=.16)
 ax.set_title('03　街路横断（x=19m・同一水平/垂直尺度）',loc='left',fontsize=11,fontweight='bold',pad=4)
 return
# Design geometry QA: positive footprints, extents, road collision, accessible centre-line grade.
tests=[]
def ck(ok,key,detail=None):
 tests.append({'check':key,'pass':bool(ok),'detail':detail})
 if not ok: raise ValueError((key,detail))
def overlap(a,b):
 return min(a['x']+a['w'],b['x']+b['w'])>max(a['x'],b['x'])+1e-7 and min(a['y']+a['d'],b['y']+b['d'])>max(a['y'],b['y'])+1e-7
for cid,c in configs.items():
 floor=[]
 ck(c['formal_adoption']==False and c['actual_location'] is None,cid+' no adoption or placed location')
 for i,v in enumerate(c['build']):
  ck(v['x']>=0 and v['y']>=0 and v['x']+v['w']<=120 and v['y']+v['d']<=90 and min(v['w'],v['d'],v['height'])>0,cid+' bounded volume '+v['id'])
  ck(v['y']+v['d']<=35 or v['y']>=55,cid+' no footprint in roads/sidewalks '+v['id'])
  for w in c['build'][:i]: ck(not overlap(v,w),cid+' nonoverlap '+v['id']+' '+w['id'])
  floor.append({'id':v['id'],'footprint_area_m2':v['w']*v['d'],'entry_elevation_relative_m':round(z(c,v['entry'][1]),3),'height_m_without_pitched_roof':v['height']})
 for q in c['route_graph_candidate']:
  maxgrade=0
  for a,b0 in zip(q['points'][:-1],q['points'][1:]):
   pts=np.array(a)+np.linspace(0,1,101)[:,None]*(np.array(b0)-a)
   zz=np.array([z(c,float(y)) for x,y in pts])
   lengths=np.linalg.norm(np.diff(pts,axis=0),axis=1)
   grade=np.max(abs(np.diff(zz)/lengths))*100
   maxgrade=max(maxgrade,float(grade))
   # centreline exclusive interior footprint intersection (entry on boundary allowed)
   for v in c['build']:
    xy=pts[:-1]
    bad=((xy[:,0]>v['x'])&(xy[:,0]<v['x']+v['w'])&(xy[:,1]>v['y'])&(xy[:,1]<v['y']+v['d'])).any()
    ck(not bad,cid+' route centre clear '+q['id']+' '+v['id'])
  ck(maxgrade<=c['grade_target_max_pct']+1e-7,cid+' candidate route grade '+q['id'],round(maxgrade,3))
  q['max_drawn_grade_pct']=round(maxgrade,3)
 c['geometry_summary']=floor
 c['max_candidate_route_grade_pct']=max(q['max_drawn_grade_pct'] for q in c['route_graph_candidate'])
 c['unknowns']=['regional fixture dimensions schematic, overhead clearance, canopy support, deck/retaining/drainage/water/solar performance unverified','actual local terrain, soil/water/flood/temperature and climate','building design, capacity, materials and code','actual population, dwelling occupancy, stock or people','full 2m walk path clear width / door swing / wheelchair turn radius / actual wheelchair or walking test','construction and service / utility / transport authorisation','final appearance style match not tested']
 # individual sheets with architectural diagram, neutral soft materials not final art.
 fig=plt.figure(figsize=(15.2,10.4),facecolor='#FAF7F1',dpi=145)
 gs=fig.add_gridspec(2,2,left=.045,right=.96,bottom=.10,top=.82,width_ratios=[1.00,1.0],height_ratios=[1.6,1],wspace=.10,hspace=.36)
 ax=fig.add_subplot(gs[0,0]);plan(ax,c);ax2=fig.add_subplot(gs[0,1]);iso(ax2,c)
 ax3=fig.add_subplot(gs[1,0]);section(ax3,c)
 ax4=fig.add_subplot(gs[1,1]);ax4.axis('off')
 ax4.text(.0,.97,'04　設計の違いと機能の成立条件',fontsize=11,fontweight='bold',ha='left',va='top',transform=ax4.transAxes)
 y=.82
 for k,t in enumerate(c['flags']):
  ax4.text(.02,y,f'{k+1:02}',fontsize=10,color=C['route'],ha='left',va='top',fontweight='bold',transform=ax4.transAxes)
  ax4.text(.09,y,t,fontsize=10,color='#34484A',ha='left',va='top',transform=ax4.transAxes)
  y-=.17
 ax4.text(.0,.24,'歩行経路候補',fontsize=9,fontweight='bold',transform=ax4.transAxes)
 ax4.text(.0,.11,f"幅目標 2.0m / 最大縦断勾配 {c['max_candidate_route_grade_pct']:.1f}%（模式図の中心線のみ）",fontsize=9,transform=ax4.transAxes,color='#324B4E')
 ax4.text(.0,.02,'敷地・建築・収容人数・実設備・アクセス規則は未確定。',fontsize=8,transform=ax4.transAxes,color='#687C7D')
 fig.text(.045,.935,cid+'  '+c['name']+'｜'+c['typology'],fontsize=21,fontweight='bold',color='#273D41')
 fig.text(.045,.893,c['country'],fontsize=12,color='#4C6361')
 fig.text(.045,.86,c['natural']+'  ｜  '+c['terrain_note'],fontsize=10,color='#556764')
 fig.text(.045,.045,'これは独自の設計・計測模式図。原画採用・モデル生成・実際の街への配置・物理実測・作風一致・本人承認を意味しない。',fontsize=9,color='#657675')
 fig.text(.96,.045,'LIVS  /  WORLD104  /  '+cid,fontsize=9,ha='right',color='#657675')
 fig.savefig(OUT/(cid+'-street.png'),bbox_inches=None,pad_inches=.15,facecolor=fig.get_facecolor())
 plt.close(fig)
# Summary comparison, common plan footprints at same scale.
fig=plt.figure(figsize=(13.5,12.5),dpi=140,facecolor='#FAF7F1')
gs=fig.add_gridspec(3,2,left=.06,right=.96,top=.9,bottom=.07,hspace=.29,wspace=.09)
for i,(cid,c) in enumerate(configs.items()):
 ax=fig.add_subplot(gs[i//2,i%2]);plan(ax,c);ax.set_title(cid+'  '+c['name']+'｜'+c['typology'],loc='left',fontsize=12,fontweight='bold')
ax=fig.add_subplot(gs[2,1]);ax.axis('off')
ax.text(0,0.96,'同じ街区機能を、異なる環境で検証',fontsize=13,fontweight='bold',color='#263D41',transform=ax.transAxes)
y=.80
for cid,c in configs.items():
 ax.text(.0,y,cid+' '+c['name'],fontsize=10,fontweight='bold',color='#324A4A',transform=ax.transAxes)
 ax.text(.0,y-.065,c['climate'],fontsize=9,color='#4F6666',transform=ax.transAxes)
 y-=.16
fig.text(.06,.956,'LIVS｜5地域の街区設計比較',fontsize=22,fontweight='bold',color='#273D41')
fig.text(.06,.925,'すべて同じ120×90mの仮の比較枠。実際の都市座標・人口・建設予定ではない。',fontsize=11,color='#4C6361')
fig.savefig(OUT/'regional-streets-comparison.png',facecolor=fig.get_facecolor());plt.close(fig)
# data and readme
(OUT/'typologies.json').write_text(json.dumps({'status':'schematic_design_only_not_3D_or_adopted','reference_source':'WORLD102 geography.md and WORLD103 world refs (fixed prior candidate); LIVS-STYLE-01 R01 exact unchanged','style_guide_git_blob':'18b8aa3c6dbe2d0a2c42e60b911d63b6f9ead412','types':configs},ensure_ascii=False,indent=2)+'\n')
(OUT/'validation.json').write_text(json.dumps({'status':'2D geometry and candidate centre-line grades only','checks':len(tests),'passed':sum(t['pass'] for t in tests),'failed':sum(not t['pass'] for t in tests),'actual_accessibility_certification':False,'visual_style_adoption':False,'actual_3d_models_generated':False,'runtime_tests':0,'details':tests},ensure_ascii=False,indent=2)+'\n')
md=['# WORLD104｜5地域の街区造形・機能設計候補','','採用作風は変更しない。LIVS-STYLE-01 R01 のST-AR、ST-LD、ST-WE、ST-OBに従い、寸法・用途・輪郭・主要な面を同一条件で比較する**設計・計測模式図**。画像は完成作品・実レンダー・スタイル見本の採用ではない。現実都市の固有建築・ロゴ・街区地図を複製せず、W103の出典から機能と地域性を研究して起こしたオリジナルの試験候補。','','[5地域の比較](regional-streets-comparison.png)','','共通120×90 m、各候補6棟（住宅2、店舗、学校、診療所、職場）と公共空間、中央10m道路、両側5m歩行帯、横断経路。各区画は世界座標未割当の架空の比較枠。住居2棟などの数は実際の街区人口・実設備量を示さない。全て同一の人口や密度にならないよう個別の土地需要・地域ルール・交通・資源を後段で接続。歩行の明示的なルート幅2m・斜度5%以下はこの模式検証の設計値で、実際のバリアフリー法規を意味しない。扉、回転、路面、実歩行・車椅子などの立体接触検証が必要。','','|国|地域タイプ|住棟候補高さ|歩行ルート中心線最大勾配|画像|','|--|--|--|--|--|']
for cid,c in configs.items():
  heights=[b['height'] for b in c['build'] if b['type']=='housing']
  md.append(f"|{cid} {c['name']}|{c['typology']}|{min(heights)}〜{max(heights)}m（屋根別）|{c['max_candidate_route_grade_pct']}%|[{cid}平面＋量感＋断面]({cid}-street.png)|")
for cid,c in configs.items():
 md.extend(['',f"## {cid} {c['name']}",c['country'],c['natural']+'。'+c['terrain_note'],'- '+c['climate']]+['- '+t for t in c['flags']]+['- 地域別小部材の比較候補：'+ '、'.join(dict.fromkeys(x['label'] for x in c['regional_features_candidate']))+'。部材の接続・支持・容量・実機能は未検証。','- 実建物・実医療・実学校・収容人数・人口定着は未確認。敷地位置・自然条件が成立した後に決める。'])
md+=['','## 検査の限界','','- 2D建物境界・道路/歩道との交差・経路中心線と敷地の非貫通・仮高低差からの縦断勾配を数値検査。実際のルート幅全域・入口/扉、横断勾配、避難・火災、車両・地盤・耐水・配管と材料は未実測。','- 検査モデルは図と同じ座標の長方形；立体空間の原本や建築構造計算は未取得。外観品質は採用原画・対象別見本・実モデルレンダー・本人承認を分離する。','- 国の自然平均はW102の粗格子比較値で、街区に直接適用しない。局所の自然・水収支・気象・地形・地域の需要の実データで繰り返し検証する。',f'- 図面の限定検査 {len(tests)}/{len(tests)} 合格、ゲーム実機・正式採用なし。']
(OUT/'README.md').write_text('\n'.join(md)+'\n')
print('rendered',len(configs),'individual sheets + comparison;', len(tests),'checks')
