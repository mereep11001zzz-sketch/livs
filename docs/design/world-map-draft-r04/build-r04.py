import json, math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
D=Path(__file__).parent
base=D/'../world-map-draft-r03'
if not base.exists():base=D
old=json.loads((base/'landmask-rle.json').read_text())
meta=json.loads((base/'world-map-draft-03.json').read_text());W,H=old['width'],old['height']
m=np.zeros((H,W),bool)
for y,rs in enumerate(old['rows']):
 for a,b in rs:m[y,a:b]=True
lab,n=ndimage.label(m,structure=np.ones((3,3),int));assert all((lab==i).any() for i in meta['mainland_component_labels'].values())
def xy(lon,lat):return ((lon+180)/360*W,(1-np.sin(np.radians(lat)))*H/2)
def pos(lon,lat):
 x,y=xy(lon,lat);return min(H-1,int(y)),int(x)%W
def smooth(p,steps=12):
 p=np.array(p,float);out=[]
 for i in range(len(p)):
  a,b,c,d=p[(i-1)%len(p)],p[i],p[(i+1)%len(p)],p[(i+2)%len(p)]
  for t in np.arange(steps)/steps:out.append((.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)).tolist())
 return out
def poly(p):
 im=Image.new('L',(W,H),0);ImageDraw.Draw(im).polygon([xy(*q) for q in smooth(p)],fill=1);return np.asarray(im,dtype=bool)
# Independent C6: move C6 and its southern nearby island region into a more isolated southern ocean.
centers=ndimage.center_of_mass(m,lab,np.arange(1,n+1))
ids=[]
for i,(y,x) in enumerate(centers,1):
 lon=x/W*360-180;lat=np.degrees(np.arcsin(np.clip(1-2*y/H,-1,1)))
 if ((lon>111 or lon<-175) and -58<lat<-15) or i==meta['mainland_component_labels']['C6']:ids.append(i)
# keep every selected island and land area, shift as a coherent region in equal-area frame
group=np.isin(lab,ids)
dx=-int(round(57/360*W));dy=32
rel=np.roll(ndimage.shift(group.astype(np.uint8),(dy,0),order=0,mode='constant',cval=0),dx,axis=1).astype(bool)
assert rel.sum()==group.sum(),(rel.sum(),group.sum())
remaining=m&~group
assert not (ndimage.binary_dilation(rel,iterations=10)&remaining).any(), 'new C6 touches other land'
r=remaining|rel
# Independent, authored large coastal features; use realistic regional variations rather than uniformly noise.
edits=[
 ('C3 eastern gulf','water',[(50,1),(46,3),(40,3),(35,1),(31,-2),(29,-5),(33,-7),(38,-7),(43,-9),(50,-11),(53,-4)]),
 ('C5 southeast peninsula','land',[(-40,-16),(-35,-15),(-29,-17),(-25,-20),(-28,-23),(-34,-24),(-38,-22),(-43,-20)]),
 ('C5 eastern inlet','water',[(-29,-3),(-32,-4),(-37,-6),(-42,-8),(-43,-11),(-40,-12),(-34,-10),(-27,-11),(-25,-5)]),
 ('C4 western inlet','water',[(-133,40),(-128,40),(-120,39),(-115,37),(-113,35),(-119,34),(-125,32),(-131,33)]),
 ('C3 west offshore island','land',[(-29,-7),(-26,-5),(-24,-7),(-24,-11),(-27,-15),(-31,-14),(-32,-10)]),
 ('C3 west island companion','land',[(-35,-12),(-33.8,-11.8),(-33.1,-13.5),(-34.7,-14.5)])
]
delta=[]
for name,op,p in edits:
 pre=r.copy();m1=poly(p)
 if op=='water':r &= ~m1
 else:r |= m1
 delta.append({'name':name,'operation':op,'points_lon_lat':p,'changed_pixels':int((pre!=r).sum())})
final_lab,n2=ndimage.label(r,structure=np.ones((3,3),int))
labels=meta['labels_lon_lat'].copy()
x,y=xy(*labels['C6']);labels['C6']=[(x+dx)/W*360-180,np.degrees(np.arcsin(1-2*(y+dy)/H))]
comps={k:int(final_lab[pos(*v)]) for k,v in labels.items()}
assert all(comps.values()),comps
assert comps['C1']==comps['C2'] and len(set(comps.values()))==6,comps
# Ensure moved group remains independent and main C6 is among moved components.
assert (rel & (final_lab==comps['C6'])).any()
frac=100*float(r.mean());assert 35<=frac<=40,frac
print('land',frac,'comps',comps,'move IDs',ids,'deltas',[(x['name'],x['changed_pixels']) for x in delta])
rows=[]
for row in r:
 idx=np.flatnonzero(np.diff(np.r_[False,row,False].astype(np.int8)));rows.append(idx.reshape(-1,2).tolist())
re=np.zeros_like(r)
for y,runs in enumerate(rows):
 for a,b in runs:re[y,a:b]=1
assert np.array_equal(re,r)
md={'status':'R04 visual outline proposal, not approved or terrain simulation','parent':'R03','source':'Natural Earth public domain through R03, edited here','radius_km':1250,'land_pct':frac,'projection':old['projection'],'mainland_component_labels':comps,'labels_lon_lat':labels,'C6_move':{'dx_pixels':dx,'dy_pixels':dy,'source_component_labels':ids,'land_pixels_preserved':int(group.sum())},'coastal_edits':delta,'japan_inspired_archipelago_candidate':meta['japan_inspired_archipelago_candidate'],'landmask':'landmask-r04-rle.json'}
(D/'world-map-draft-04.json').write_text(json.dumps(md,ensure_ascii=False,indent=2))
(D/'landmask-r04-rle.json').write_text(json.dumps({**{k:v for k,v in old.items() if k!='rows'},'rows':rows},separators=(',',':')))
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP';plt.rcParams['svg.fonttype']='none'
bg='#f3f1e8';ink='#263d40';pale='#5e7271'
def eq(m):
 lat=np.linspace(90,-90,900);iy=np.clip(((1-np.sin(np.radians(lat)))*H/2).astype(int),0,H-1);return m[iy,:]
def tex(m):
 m=eq(m);a=np.empty((*m.shape,3),np.uint8);a[:]=[213,229,233];a[m]=[138,165,138];return a
fig=plt.figure(figsize=(12,11),dpi=160,facecolor=bg)
fig.text(.063,.959,'LIVS  |  地球らしさと独自性',fontsize=29,weight='bold',color=ink)
fig.text(.063,.926,'WORLD MAP DRAFT 04　/　大陸の再配置と独自海岸線の候補',fontsize=13,color=pale)
a=fig.add_axes([.065,.585,.87,.30]);a.imshow(tex(m),extent=(-180,180,-90,90),origin='upper',aspect=.66);a.set_title('前案 R03｜実地球を強く参考にした地理',loc='left',weight='bold',color=ink,fontsize=15,pad=8)
b=fig.add_axes([.065,.135,.87,.40]);b.imshow(tex(r),extent=(-180,180,-90,90),origin='upper',aspect=.66);b.set_title('新候補 R04｜独立大陸・湾・半島を再構成',loc='left',weight='bold',color=ink,fontsize=15,pad=8)
for ax in (a,b):
 ax.set_xlim(-180,180);ax.set_ylim(-90,90);ax.set_xticks(np.arange(-180,181,60));ax.set_yticks([-60,0,60]);ax.tick_params(labelsize=9,length=0,colors=pale);ax.grid(alpha=.38,color='#a6b9bf',lw=.5)
 for s in ax.spines.values():s.set_color('#a6b9bf')
for k,(lo,la) in labels.items():b.text(lo,la,k,ha='center',va='center',fontsize=13,weight='bold',color=ink,bbox=dict(facecolor=bg,edgecolor='none',boxstyle='round,pad=.18',alpha=.90))
for title,pt,tx in [('西岸の新しい湾',(-117,36),(-143,16)),('新半島',(-29,-20),(-7,-33)),('東岸の内湾',(35,-4),(57,8)),('独立した南方大陸',tuple(labels['C6']),(115,-49))]:
 b.annotate(title,xy=pt,xytext=tx,ha='center',fontsize=10,color=ink,arrowprops=dict(arrowstyle='-',color=ink,lw=.9),bbox=dict(facecolor=bg,edgecolor='none',pad=2))
fig.text(.065,.085,f'陸地 {frac:.2f}% / 海 {100-frac:.2f}%　7大陸の接続関係を維持',fontsize=14,weight='bold',color=ink)
fig.text(.065,.055,'C6を南方の海へ移動し、C3・C4・C5の湾・半島・島形を個別に変更。詳細地質・気候・国境は未確定。',fontsize=10,color=pale)
fig.text(.065,.028,'地理参照：Natural Earth（public domain）を使ったR03から差分編集。候補であり最終地図ではない。',fontsize=10,color=pale)
fig.savefig(D/'LIVS-WORLD-DRAFT-04.png',facecolor=bg);fig.savefig(D/'LIVS-WORLD-DRAFT-04.svg',facecolor=bg)
