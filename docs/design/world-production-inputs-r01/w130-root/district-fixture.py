"""Design geometry, not production assets or runtime. Units m, EX01 X-east,Z-north,Y-up."""
from pathlib import Path
import csv,json,math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.font_manager import FontProperties
from collections import defaultdict
P=Path(__file__).resolve().parent
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
# Plausible test rectangles, not urban capacity estimates. Details of parking, water, fire egress unverified.
# [id, label, xmin,zmin,xmax,zmax, floors, type, entry node]
b=[
 ['D-HOME','住宅＋EX01',12,108,36,134,2,'housing','H'],
 ['D-STORE','店舗・在庫',50,110,80,136,1,'shop','S'],
 ['D-WORK','工房・職場',94,108,128,136,1,'work','W'],
 ['D-SCHOOL','学習・集会',146,108,188,136,2,'school','E'],
 ['D-CLINIC','診療・相談',12,26,42,53,1,'clinic','C'],
 ['D-SERVICE','行政・交通',56,26,86,53,1,'service','A'],
 ['D-SPORT','運動・余暇',102,22,136,54,1,'sport','P'],
 ['D-NATURE','庭・水辺',151,20,190,55,0,'nature','N'],
]
nodes={'H':(24,108),'S':(65,110),'W':(111,108),'E':(167,108),'C':(27,53),'A':(71,53),'P':(119,54),'N':(170,55),
       'H0':(24,88),'S0':(65,88),'W0':(111,88),'E0':(167,88),'C0':(27,72),'A0':(71,72),'P0':(119,72),'N0':(170,72),
       'X1n':(45,88),'X1s':(45,72),'X2n':(143,88),'X2s':(143,72)}
north=['H0','X1n','S0','W0','X2n','E0']; south=['C0','X1s','A0','P0','X2s','N0']
edges=[(a,b,2.4,'footpath') for seq in [north,south] for a,b in zip(seq,seq[1:])]
edges += [(n,n+'0',2.4,'entry_path') for n in ['H','S','W','E','C','A','P','N']]
edges += [('X1n','X1s',3,'crossing'),('X2n','X2s',3,'crossing')]
# Dedicated roadway between pavements, no unsupported crossing by direct teleport.
road=[0,76,200,84]
room=[15,112,21,117,2.7] # EX01 6x5m, preserved as nested candidate test.
ramp=[180,57,190,59,0.4] # 10m run/0.4m rise=4%; not claimed construction compliance
# Edges are axis aligned; street geometry tests ignore future obstacles/grade, ramp separate.
def overlap(a,b): return min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1])
def connected(eds):
 g=defaultdict(set)
 for u,v,*_ in eds:g[u].add(v);g[v].add(u)
 seen={'H'};stack=['H']
 while stack:
  for n in g[stack.pop()]-seen:seen.add(n);stack.append(n)
 return seen
def check(bs,es):
 reasons=[]
 for i,x in enumerate(bs):
  rect=x[2:6]
  if not 0<=rect[0]<rect[2]<=200 or not 0<=rect[1]<rect[3]<=160:reasons.append('out_of_bounds')
  if any(overlap(rect,y[2:6]) for y in bs[i+1:]):reasons.append('overlap')
  px,pz=nodes[x[-1]]
  if not (rect[0]<=px<=rect[2] and rect[1]<=pz<=rect[3] and (px in [rect[0],rect[2]] or pz in [rect[1],rect[3]])):reasons.append('entry_not_on_boundary')
  if overlap(rect,road):reasons.append('road_collision')
 for u,v,width,kind in es:
  x,z=nodes[u];X,Z=nodes[v];dr=math.hypot(X-x,Z-z)
  if not dr>0 or width<=0 or not (x==X or z==Z):reasons.append('invalid_edge')
  if kind=='crossing' and not (x==X and min(z,Z)<road[1] and max(z,Z)>road[3]):reasons.append('invalid_crossing')
  if kind!='crossing' and min(z,Z)<road[1] and max(z,Z)>road[3]:reasons.append('unmarked_crossing')
  for row in bs:
   rect=row[2:6]
   # centerline interior overlap (entry boundary allowed).
   if x==X and rect[0]<x<rect[2] and min(z,Z)<rect[3] and max(z,Z)>rect[1]:reasons.append('path_crosses_footprint')
   if z==Z and rect[1]<z<rect[3] and min(x,X)<rect[2] and max(x,X)>rect[0]:reasons.append('path_crosses_footprint')
 if not {r[-1] for r in bs}<=connected(es):reasons.append('disconnected')
 home=bs[0][2:6]
 if not (home[0]<=room[0]<room[2]<=home[2] and home[1]<=room[1]<room[3]<=home[3]):reasons.append('room_outside_home')
 if (room[2]-room[0],room[3]-room[1],room[4])!=(6,5,2.7):reasons.append('EX01_dimensions_changed')
 return reasons
assert check(b,edges)==[]
assert check(b,[x for x in edges if x[3]!='crossing'])==['disconnected']
bad=[r.copy() for r in b];bad[1][2]=30
assert 'overlap' in check(bad,edges)
assert 'unmarked_crossing' in check(b,edges+[('X1n','X1s',2,'footpath')])
assert len(connected([e for e in edges if e[:2]!=('X1n','X1s')]))==len(nodes)
out={'status':'design_candidate_NOT_game','coordinate_frame':'EX01 X east, Z north, Y up; units m','extent_m':[200,160],'buildings':[dict(zip(['id','label','xmin','zmin','xmax','zmax','floors','use','entry'],row)) for row in b],'nodes':nodes,'paths':[{'from':u,'to':v,'width_m':w,'kind':k,'length_m':math.dist(nodes[u],nodes[v])} for u,v,w,k in edges],'road_bound_m':road,'EX01_room_bound_height_m':room,'ramp_bound_rise_m':ramp,'geometry_checks':{'positive':1,'negative':3,'single_crossing_closure_reachable':True,'path_total_m':sum(math.dist(nodes[u],nodes[v]) for u,v,w,k in edges),'all_access_nodes':len(connected(edges))},'not_verified':['actual building structure, indoor egress and utilities','continuous collision shape, physical widths, slope/soil','capacity, supply, rendering, body models, runtime gameplay','city or national population allocation; no connection to world grid']}
(P/'district-fixture.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
fig,ax=plt.subplots(figsize=(12,9),dpi=140)
ax.set_facecolor('#f4f5f0')
ax.add_patch(Rectangle((0,76),200,8,color='#a4a7ae'))
colors=['#c4d9f1','#f5d9b7','#d7c8e2','#dfd2a6','#c6e6df','#c9dbe0','#f1c9ca','#c4dfac']
for row,col in zip(b,colors):
 i,label,x,z,X,Z,f,_,n=row
 ax.add_patch(Rectangle((x,z),X-x,Z-z,fc=col,ec='#304858',lw=1.5))
 ax.text((x+X)/2,(z+Z)/2+1,label,ha='center',va='center',fontproperties=font,fontsize=13,color='#173344')
 ax.text((x+X)/2,(z+Z)/2-5 if i!='D-HOME' else (z+Z)/2-2,i,ha='center',va='center',fontsize=8)
for u,v,w,k in edges:
 x,z=nodes[u];X,Z=nodes[v];ax.plot([x,X],[z,Z],lw=2.6,color='#117c78' if k!='crossing' else '#ef893d',solid_capstyle='round')
ax.add_patch(Rectangle((room[0],room[1]),6,5,fc='#385e90',alpha=.9))
ax.annotate('EX01  6×5m',xy=(18,114.5),xytext=(4,146),fontproperties=font,arrowprops={'arrowstyle':'->','color':'#385e90'},color='#385e90')
ax.add_patch(Rectangle((180,57),10,2,fc='#729b65',ec='#325c2b'));ax.text(185,62,'4% 坂候補',fontproperties=font,ha='center',fontsize=9)
ax.text(100,80,'道路（実寸8m候補）',ha='center',va='center',fontproperties=font,fontsize=10,color='#28333e')
ax.plot([8,28],[10,10],color='#173344',lw=3); ax.text(18,5,'20 m',ha='center',fontsize=10)
ax.annotate('北',xy=(194,148),xytext=(194,138),ha='center',fontproperties=font,arrowprops={'arrowstyle':'->','lw':1.8},fontsize=12)
ax.set(xlim=(0,200),ylim=(0,160),aspect='equal',xlabel='X (m)',ylabel='Z (m)')
fig.suptitle('LIVS 検証街区｜配置の候補、200 × 160 m',fontproperties=font,fontsize=22,y=.98)
fig.text(.5,.025,'緑：歩行経路候補　橙：横断接続　建物・設備・容量・ゲームは未検証／本編地図ではない',ha='center',fontsize=12,fontproperties=font)
fig.tight_layout(rect=[0,.05,1,.94]);fig.savefig(P/'LIVS-WORLD130-district.png',bbox_inches='tight');plt.close(fig)
print(out['geometry_checks'])
