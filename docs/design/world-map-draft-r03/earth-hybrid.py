import json,numpy as np, math
from scipy import ndimage
from PIL import Image,ImageDraw
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from pathlib import Path
D=Path(__file__).parent
W,H=3000,1500
def xy(lon,lat):return ((lon+180)/360*W,(1-np.sin(np.radians(lat)))*H/2)
def pos(lon,lat):
 x,y=xy(lon,lat);return min(H-1,int(y)),int(x)%W
src=json.loads((D/'ne_110m_land.geojson').read_text())
im=Image.new('L',(W,H),0);draw=ImageDraw.Draw(im)
for f in src['features']:
 for i,q in enumerate(f['geometry']['coordinates']):draw.polygon([xy(*t) for t in q],fill=1 if i==0 else 0)
earth=np.asarray(im,dtype=bool).copy()
def poly(points):
 a=Image.new('L',(W,H),0);ImageDraw.Draw(a).polygon([xy(*q) for q in points],fill=1);return np.asarray(a,dtype=bool)
# Moderately wider natural straits than their Earth counterparts; reference geography is not final.
central_cut=[(-84.5,12.7),(-79.9,12.6),(-76.8,10.1),(-74.9,7.0),(-79.5,3.3),(-83.1,4.0),(-84.8,8.6)]
suez_cut=[(29.2,34.5),(34.8,34.8),(36.7,31.0),(35.6,27.4),(33.9,25.0),(29.7,26.8)]
gibraltar_cut=[(-9.0,37.4),(-1.1,38.6),(2.4,35.0),(-2.4,32.5),(-9.5,33.8)]
# Fictional seaways separate the Europe- and Asia-inspired continental regions,
# leaving one broad natural land neck rather than duplicating the Ural boundary.
north_cut=[(46,89.9),(61,89.9),(62,72),(59,64),(56.8,61),(55.2,57),(53.7,54),(51.8,53),(49.4,55),(48.2,59),(48.4,63),(44.5,68),(43.9,76)]
south_cut=[(44,10),(54,10),(60,20),(58.9,29),(55.7,33),(56.9,38),(54.8,42),(55,47),(52.6,49.2),(50.1,48.7),(48.4,45),(47.9,40),(45.5,35),(46.7,30),(45.2,20)]
# Smooth authored outlines without introducing high-frequency noise.
def smooth(p,steps=10):
 p=np.array(p,float);out=[]
 for i in range(len(p)):
  a,b,c,d=p[(i-1)%len(p)],p[i],p[(i+1)%len(p)],p[(i+2)%len(p)]
  for t in np.arange(steps)/steps:
   out.append((.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)).tolist())
 return out
north_cut=smooth(north_cut);south_cut=smooth(south_cut)
cuts=poly(central_cut)|poly(suez_cut)|poly(gibraltar_cut)|poly(north_cut)|poly(south_cut)
land=earth&~cuts
lab,n=ndimage.label(land,structure=np.ones((3,3),int));counts=np.bincount(lab.ravel())
anchors={'C1':(90,46),'C2':(20,52),'C3':(18,6),'C4':(-103,45),'C5':(-56,-13),'C6':(135,-25),'C7':(0,-86)}
ids={k:int(lab[pos(*v)]) for k,v in anchors.items()};assert all(ids.values()) and ids['C1']==ids['C2'] and len(set(ids.values()))==6
dist,ind=ndimage.distance_transform_edt(~land,return_indices=True);nearest=lab[ind[0],ind[1]]
near_count=counts[nearest]
boundary=ndimage.maximum_filter(nearest,size=7)!=ndimage.minimum_filter(nearest,size=7)
yy,xx=np.mgrid[0:H,0:W];xn=xx/W*2-1;yn=1-yy/H*2
var=1+.19*np.sin(3*np.pi*xn+1.7*yn)*np.cos(2.5*np.pi*yn)+.10*np.sin(9*np.pi*xn-6*yn)
radius=25
budget=np.minimum(radius*var,np.maximum(1.0,np.sqrt(near_count)*.135))
# Keep existing semi-enclosed seas and island arcs from being filled by the area adjustment.
lon=xx/W*360-180;lat=np.degrees(np.arcsin(yn));sensitive=((lon>-15)&(lon<45)&(lat>28)&(lat<49))|((lon>115)&(lon<150)&(lat>20)&(lat<50))|((lon>-100)&(lon<-58)&(lat>0)&(lat<25));budget=np.where(sensitive,budget*.30,budget);budget=np.where(lat>65,budget*.40,budget)
final=(land|((dist<=budget)&~boundary))&~cuts
# Real reference geometry is strongly adapted. The continuous coordinate transform is fictional:
# distortion varies by region and preserves the spherical longitude seam.
xsrc=(xn+.035*np.sin(np.pi*yn*1.4)+.035*np.cos(np.pi*xn-yn*2)*(1-yn**2)+.009*np.sin(3*np.pi*xn+yn*2)*(1-yn**2)+1)%2-1
ysrc=yn+(1-yn**2)*(.038*np.sin(np.pi*xn+yn*1.5)-.025*np.cos(2*np.pi*xn-yn*2)+.008*np.sin(3*np.pi*xn+yn*2))
sy=np.clip(np.rint((1-ysrc)*H/2).astype(int),0,H-1);sx=np.rint((xsrc+1)*W/2).astype(int)%W
# Distinct islands in the widened strait; avoid placing any where ordinary land is present.
def island(lon,lat,rx,ry,phase):
 a=np.linspace(0,2*np.pi,24,endpoint=False);r=1+.16*np.sin(3*a+phase)+.08*np.cos(5*a+phase);return [[lon+rx*rr*np.cos(t),lat+ry*rr*np.sin(t)] for t,rr in zip(a,r)]
islands=[island(-81.9,10.7,.65,.45,1),island(-79.6,8.3,.7,.48,2),island(-77.6,6.9,.42,.36,3)]
added=[]
for p in islands:
 i=poly(p)
 if (ndimage.binary_dilation(i,iterations=4)&final).any():continue
 final|=i;added.append(p)
assert len(added)==3
pre,nn=ndimage.label(final,structure=np.ones((3,3),int));print('pre', {k:int(pre[pos(*v)]) for k,v in anchors.items()})
# Cut the narrow neck only in a second check to see whether this seaway pair is the only land connection.
neck_probe=poly([(40,47),(64,47),(64,55),(40,55)])
probe_labels,_=ndimage.label(final&~neck_probe,structure=np.ones((3,3),int));neck_only=(probe_labels[pos(*anchors['C1'])]!=probe_labels[pos(*anchors['C2'])]);print('neck-only:',neck_only);assert neck_only
result=final[sy,sx];group=pre[sy,sx];gmax=ndimage.maximum_filter(group,size=3);gmin=ndimage.minimum_filter(np.where(group>0,group,99999),size=3);result &= ~((gmax!=gmin)&(gmin<99999));result_labels,n=ndimage.label(result,structure=np.ones((3,3),int))
mapped={}
for k,v in ids.items():
 candidates=result_labels[(lab[sy,sx]==v)&result]
 mapped[k]=int(np.bincount(candidates[candidates>0]).argmax()) if np.any(candidates>0) else 0
assert mapped['C1']==mapped['C2'] and len(set(mapped.values()))==6,mapped
frac=float(result.mean()*100);print('land',frac,'components',mapped,'islands',len(added))
assert 35<=frac<=40
# Stable source and generation algorithm; raster design data (not final GIS or terrain).
Image.fromarray(result.astype(np.uint8)*255).save(D/'LIVS-WORLD-DRAFT-03-landmask.png')
rows=[]
for row in result:
 idx=np.flatnonzero(np.diff(np.r_[False,row,False].astype(np.int8)))
 rows.append(idx.reshape(-1,2).tolist())
recovered=np.zeros_like(result)
for y,runs in enumerate(rows):
 for a,b in runs:recovered[y,a:b]=True
assert np.array_equal(result,recovered)
(D/'landmask-rle.json').write_text(json.dumps({"width":W,"height":H,"projection":"equal-area x=lon/180, y=sin(lat); rows north to south, columns west to east","encoding":"one list per row containing zero-based half-open runs [start,end] of land pixels","rows":rows},separators=(',',':')))
# World labels in transformed coordinates using nearest mapped anchor.
def fwd(lon,lat):
 y,x=pos(lon,lat);dist2=(sy-y)**2+(((sx-x+W//2)%W)-W//2)**2;ii,jj=np.unravel_index(dist2.argmin(),dist2.shape);return (jj/W*360-180,np.degrees(np.arcsin(1-2*ii/H)))
locations={k:fwd(*v) for k,v in anchors.items()}
japan=fwd(138,36)
info={"status":"world geography visual candidate; not approved coastlines or literal Earth", "projection":"equal-area x=lon/180, y=sin(lat)", "pixel_grid":[W,H],"radius_km":1250,"reference":"Natural Earth ne_110m_land public domain, Git blob 04811d72fff2701ec67587e30ad8942675b511e3", "land_pct":frac,"mainland_component_labels":mapped,"new_strait_islands_source_frame":added,"single_neck_probe_separates_C1_C2":bool(neck_only),"C1_C2_neck_test_source_frame":[[47,47],[57,47],[57,55],[47,55]],"landmask":"landmask-rle.json","labels_lon_lat":locations,"japan_inspired_archipelago_candidate":japan,"limitations":"coastal morphology candidate from warped public domain geography, not geologic/hydrologic simulation. Prior relative group arrangement partly retained, C2 moved north/west of C1; detailed country allocation unapproved."}
(D/'world-map-draft-03.json').write_text(json.dumps(info,ensure_ascii=False,indent=2))
# Atlas comparison: same equirectangular display for real Earth and transformed world,
# measure land in equal area; no final country borders.
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP';plt.rcParams['svg.fonttype']='none'
bg='#f3f1e8';sea='#d5e5e9';ink='#263d40';pale='#5e7271';green='#8aa58a';dark='#5b7766'
def eq_view(m):
 lat=np.linspace(90,-90,900);iy=np.clip(((1-np.sin(np.radians(lat)))*H/2).astype(int),0,H-1)
 return m[iy,:]
def tex(m):
 r=np.empty((*m.shape,3),np.uint8);r[:]=[213,229,233];r[m]=[138,165,138];return r
fig=plt.figure(figsize=(12,11),dpi=160,facecolor=bg)
fig.text(.063,.959,'LIVS  |  地球に近い大陸の再構成',fontsize=27,weight='bold',color=ink)
fig.text(.063,.926,'WORLD MAP DRAFT 03    /    地球の輪郭を参照した地理候補（未採用）',fontsize=13,color=pale)
a=fig.add_axes([.065,.575,.87,.305]);a.imshow(tex(eq_view(earth)),extent=(-180,180,-90,90),origin='upper',aspect=.66);a.set_title('参照：実地球の大陸・島々',loc='left',fontsize=16,weight='bold',color=ink,pad=8)
b=fig.add_axes([.065,.135,.87,.40]);b.imshow(tex(eq_view(result)),extent=(-180,180,-90,90),origin='upper',aspect=.66);b.set_title('候補：独自の地形・地峡・海峡に再構成したLIVS',loc='left',fontsize=16,weight='bold',color=ink,pad=8)
for ax in [a,b]:
 ax.set_xlim(-180,180);ax.set_ylim(-90,90);ax.set_xticks(np.arange(-180,181,60));ax.set_yticks([-60,0,60]);ax.grid(alpha=.45,color='#a6b9bf',lw=.5);ax.tick_params(labelsize=9,length=0,colors=pale);ax.set_axisbelow(False)
 for s in ax.spines.values():s.set_color('#a6b9bf')
for k,(lon,lat) in locations.items():b.text(lon,lat,k,ha='center',va='center',weight='bold',fontsize=13,color=ink,bbox=dict(facecolor=bg,edgecolor='none',boxstyle='round,pad=.18',alpha=.88))
nl,nlat=fwd(52.5,51);b.annotate('地峡候補',xy=(nl,nlat),xytext=(37,20),ha='center',fontsize=10,color=ink,arrowprops=dict(arrowstyle='-',color=ink,lw=.8),bbox=dict(facecolor=bg,edgecolor='none',pad=2))
lon,lat=japan;b.annotate('日本モチーフ群島の候補',xy=(lon,lat),xytext=(112,10),ha='center',color=ink,fontsize=10,arrowprops=dict(arrowstyle='-',color=ink,lw=.9),bbox=dict(facecolor=bg,edgecolor='none',pad=2))
fig.text(.065,.085,f'陸地 {frac:.2f}% / 海 {100-frac:.2f}%　半径1,250km　7大陸・地峡と海峡の連結を検証',fontsize=13,weight='bold',color=ink)
fig.text(.065,.054,'大陸の相対位置・輪郭・島を再構成。国境・海岸線・山脈や水系の具体形状は未確定。',fontsize=11,color=pale)
fig.text(.065,.027,'地理参照：Natural Earth（public domain）。地図の元データを加工した候補で、最終世界地図ではない。',fontsize=10,color=pale)
fig.savefig(D/'LIVS-WORLD-DRAFT-03.png',facecolor=bg);fig.savefig(D/'LIVS-WORLD-DRAFT-03.svg',facecolor=bg);plt.close(fig)
