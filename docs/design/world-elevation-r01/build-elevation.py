#!/usr/bin/env python3
"""LIVS R04 relief draft. Design fields, not physical geology or runtime terrain."""
import json, math, hashlib
from pathlib import Path
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager, colors
from matplotlib.patheffects import withStroke
P=Path(__file__).resolve().parent; D=P.parent; R=1250.
def read(f): return json.loads((D/f).read_text())
d=read('world-map-draft-r04/landmask-r04-rle.json')
W,H=d['width'],d['height']
land=np.zeros((H,W),bool)
for y,r in enumerate(d['rows']):
    for a,b in r:land[y,a:b]=True
# Water label with periodic longitude; outer ocean is probe 30W 0N.
labs,n=ndimage.label(~land); parent=np.arange(n+1)
def root(k):
    while parent[k]!=k:
        parent[k]=parent[parent[k]];k=parent[k]
    return k
for a,b in zip(labs[:,0],labs[:,-1]):
    if a and b:parent[root(a)]=root(b)
def ix(lon,lat):
    return min(H-1,max(0,int((1-math.sin(math.radians(lat)))*H/2))),int((lon+180)*W/360)%W
ocean=(~land)&(np.array([root(k) for k in range(n+1)])[labs]==root(labs[ix(-30,0)]))
lakes=(~land)&~ocean
lon=(np.arange(W)+.5)*360/W-180; lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H))
def xyz(lo,la):
    lo,la=np.broadcast_arrays(np.radians(lo),np.radians(la))
    return np.stack([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)],axis=-1)
def arc(dist):return 2*R*np.arcsin(np.minimum(dist/2,1))
# Coarse continuous background, exact coastline kept in final full grid.
CW,CH=600,300; clo=(np.arange(CW)+.5)*360/CW-180; cla=np.degrees(np.arcsin(1-2*(np.arange(CH)+.5)/CH))
L,B=np.meshgrid(clo,cla); Q=xyz(L,B); flat=Q.reshape(-1,3)
edge=land != np.roll(land,1,axis=1);edge|=land != np.roll(land,-1,axis=1)
edge[1:]|=land[1:]!=land[:-1];edge[:-1]|=land[:-1]!=land[1:]
ey,ex=np.where(edge); coast=arc(cKDTree(xyz(lon[ex],lat[ey])).query(flat,workers=2)[0]).reshape(CH,CW)
def dist(lo,la):return arc(np.linalg.norm(Q-xyz(lo,la),axis=-1))
def gaussian(lo,la,s):return np.exp(-.5*(dist(lo,la)/s)**2)
zones={v['id']:v for v in read('world-geography-structure-r01/zones.json')['features']+read('world-plate-structure-r01/plate-draft.json')['additional_guide_zones']}
def guide(k):
    p=np.array(zones[k]['points']);samples=[]
    for a,b in zip(p[:-1],p[1:]):
        q=np.linspace(a,b,100);samples.append(xyz(q[:,0],q[:,1]))
    return arc(cKDTree(np.concatenate(samples)).query(flat,workers=2)[0]).reshape(CH,CW)
z={k:guide(k) for k in zones}
def belt(k,s):return np.exp(-.5*(z[k]/s)**2)
# Broad relief by region; low-amplitude deterministic multi-scale terrain undulations.
wave=(np.sin(np.radians(L*5+B*2))*np.cos(np.radians(B*7-L*3))+.45*np.sin(np.radians(L*13+B*11))+.23*np.cos(np.radians(L*31-B*17)))/1.68
interior=1-np.exp(-coast/75)
baseL=70+interior*(200+145*wave)
# Broad G01 asymmetric plateau north of range; southern plain avoids the highland.
baseL+=2500*gaussian(79,39,175)+850*gaussian(96,39,130)
amplitude=1+.18*wave+.10*np.cos(np.radians(L*17-B*13))
baseL+=amplitude*(3900*belt('G01',24)+1150*belt('G03',50)+1200*belt('G04',55)+3700*belt('G05',37)+1300*belt('G06',45)+4800*belt('G07',35)+1350*belt('G08',50)+1550*belt('G09',42))
baseL+=650*gaussian(17,-21,125)+450*gaussian(76,-26,125)+430*gaussian(-103,51,100)+600*gaussian(25,6,66)+520*gaussian(75,45,110)+450*gaussian(-69,-35,80)+600*gaussian(12,39,65)+450*gaussian(142,37,65)
# C7 shows only illustrative bedrock/topographic support, not ice elevation or thickness.
baseL+=1400*gaussian(-10,-82,135)+900*gaussian(75,-74,95)
baseL*=.10+.90*(1-np.exp(-coast/24))
baseL=np.maximum(15,baseL)
# Shelf, slope, deep ocean floor, trenches and ridge. Depth positive internally.
shelfwidth=np.clip(105*(1+.38*wave),60,150)
baseD=60+570*(1-np.exp(-coast/20))+4400*(1-np.exp(-(coast/shelfwidth)**2))
baseD+=380*wave*(1-np.exp(-coast/140))
# G02/G10 trenches independent of simple shelf distance; varying amplitudes, not uniform axial depth
baseD+= (2750+1950*gaussian(130,25,72))*belt('G02',18)
baseD+= 3250*belt('G10',23)
ridge=np.maximum.reduce([belt(k,54) for k in ['G11N','G11M','G11S']])
baseD-=2150*ridge*(1-np.exp(-coast/100))
baseD=np.maximum(20,baseD)
def up(a):
    # map_coordinates grid-wrap on longitude, nearest at polar extents via padding.
    a=np.pad(a,((1,1),(1,1)),mode='edge');a[:,0]=a[:,-2];a[:,-1]=a[:,1]
    xx=(np.arange(W)+.5)*CW/W+.5; yy=(np.arange(H)+.5)*CH/H+.5
    return ndimage.map_coordinates(a,np.broadcast_arrays(yy[:,None],xx[None,:]),order=1).astype(np.float32)
Lh=up(baseL); Dh=up(baseD); C=up(coast)
# At coastline-adjacent cell centers force small magnitudes, not a false zero-width plateau.
Lh[edge&land]=np.minimum(Lh[edge&land],40);Dh[edge&~land]=np.minimum(Dh[edge&~land],55)
g=read('world-g01-sections-r01/g01-sections.json');sea=read('world-seafloor-sections-r01/sea-sections.json')
anchors=[]
def blend(arr, accum, weights, target, w):
    accum+=w*target;weights+=w
# Local section envelopes: at the line target profile; smoothly fade with transverse arc distance.
# At intersections use nearest line weighted smoothly, no global height scaling.
for typ,arr,specs in [('land',Lh,g['specs']),('ocean',Dh,sea['specs'])]:
    acc=np.zeros_like(arr);weight=np.zeros_like(arr)
    for spec in specs:
        if typ=='land':
            lo=spec['lon'];la=next(b['crestLat'] for b in g['bounds'] if b['lon']==lo)
            pts=np.array(spec['points']);x=np.radians(lat-la)*R
            coord=np.broadcast_to(x[:,None],arr.shape)
            transverse=R*np.abs(np.arcsin(np.clip(np.cos(np.radians(lat[:,None]))*np.sin(np.radians(lon[None,:]-lo)),-1,1)))
            segs=[pts];wbase=np.exp(-.5*(transverse/65)**2)
            # exclude opposite meridian; finite support for efficient blend
            wbase*=np.abs((lon[None,:]-lo+180)%360-180)<20
        else:
            lo,la=spec['axisLon'],spec['lat'];k=R*math.cos(math.radians(la))*math.pi/180
            coord=np.broadcast_to((((lon-lo+180)%360-180)*k)[None,:],arr.shape)
            transverse=np.abs(np.radians(lat-la)*R)
            wbase=np.broadcast_to(np.exp(-.5*(transverse[:,None]/24)**2),arr.shape)
            segs=[np.array(p) for p in spec['segments']]
        for pts in segs:
            a,b=pts[0,0],pts[-1,0]
            valid=(coord>=a)&(coord<=b)&(land if typ=='land' else ocean)
            taper=np.ones_like(coord,dtype=np.float32)
            if pts[0,1]!=0:taper*=np.clip((coord-a)/42,0,1)
            if pts[-1,1]!=0:taper*=np.clip((b-coord)/42,0,1)
            # At an actual shore, attenuate on the exact land/water class only.
            w=np.where(valid,wbase*taper,0).astype(np.float32)
            target=np.interp(coord.ravel(),pts[:,0],np.abs(pts[:,1])).reshape(arr.shape).astype(np.float32)
            blend(arr,acc,weight,target,w)
            for x,h in pts:
                if h==0:continue
                alon,alat=(lo,la+math.degrees(x/R)) if typ=='land' else (lo+x/k,la)
                yy,xx=ix(alon,alat);anchors.append(dict(kind=typ,lon=float(alon),lat=float(alat),y=yy,x=xx,height=int(h)))
    mix=np.clip(weight,0,1);arr[:]=arr*(1-mix)+acc/np.maximum(weight,1e-9)*mix
# Exact fixed constraint samples on original grid. All sampled points must be correct sign-domain.
out=np.where(land,np.maximum(Lh,1),np.where(ocean,-np.maximum(Dh,1),np.nan))
anchor_initial=[];positions=set()
for a in anchors:
    y,x,h=a['y'],a['x'],a['height'];assert (land[y,x] if h>0 else ocean[y,x]),a
    assert (y,x) not in positions,a;positions.add((y,x));anchor_initial.append(abs(float(out[y,x])-h))
    out[y,x]=h
# Maxima provisional. No clipping over an entire continent; generate fields below targets, assert.
assert np.nanmax(out)==8500, np.nanmax(out)
assert np.nanmin(out)==-10500,np.nanmin(out)
assert np.all(out[land]>0) and np.all(out[ocean]<0) and np.all(np.isnan(out[lakes]))
assert all(out[a['y'],a['x']]==a['height'] for a in anchors)
# Save reproducible integer grid locally, sentinel for inland water: no guessed water elevation.
encoded=np.where(lakes,-32768,np.rint(out)).astype('<i2')
np.savez_compressed(P/'elevation-candidate.npz',height_m=encoded,landmask=land,oceanmask=ocean)
def loc(i):
    y,x=np.unravel_index(i,out.shape);return {'lon':float(lon[x]),'lat':float(lat[y]),'m':float(out[y,x])}
stats={'status':'design-only provisional relief field; no erosion/drainage/geologic simulation; C7 bedrock candidate only; inland waters unassigned','source_hashes':{f:hashlib.sha256((D/f).read_bytes()).hexdigest() for f in ['world-map-draft-r04/landmask-r04-rle.json','world-geography-structure-r01/zones.json','world-plate-structure-r01/plate-draft.json','world-g01-sections-r01/g01-sections.json','world-seafloor-sections-r01/sea-sections.json']},'width':W,'height':H,'land_cells':int(land.sum()),'ocean_cells':int(ocean.sum()),'inland_water_cells':int(lakes.sum()),'land_percent':float(land.mean()*100),'max':loc(np.nanargmax(out)),'min':loc(np.nanargmin(out)),'anchors':anchors,'anchor_max_abs_m_before_cell_constraint':max(anchor_initial),'anchor_mean_abs_m_before_cell_constraint':float(np.mean(anchor_initial)),'anchor_max_abs_m_after_cell_constraint':0,'coast_height_contract':'R04 interface datum zero; cell-center samples signed, no production coast mesh','integer_grid_sha256':hashlib.sha256(encoded.tobytes()).hexdigest(),'land_quantiles_m':np.percentile(out[land],[10,50,90,99]).tolist(),'sea_depth_quantiles_m':np.percentile(-out[ocean],[10,50,90,99]).tolist()}
(P/'elevation-review.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n')
# Display equirectangular sampling of exact R04 grid; no interpolation across signs.
ny,nx=900,1800; la2=90-(np.arange(ny)+.5)*180/ny;lo2=-180+(np.arange(nx)+.5)*360/nx
iy=np.clip(((1-np.sin(np.radians(la2)))*H/2).astype(int),0,H-1);jx=((lo2+180)*W/360).astype(int)
F=out[np.ix_(iy,jx)];m=land[np.ix_(iy,jx)]
landc=colors.LinearSegmentedColormap.from_list('land',[(0,'#93bb95'),(.035,'#a0bc83'),(.1,'#c7c08a'),(.25,'#bda06f'),(.47,'#a67955'),(.68,'#8c7970'),(.85,'#c0b5b0'),(1,'#f2f2ed')])
seac=colors.LinearSegmentedColormap.from_list('water',[(0,'#b4dfdd'),(.06,'#68bac7'),(.20,'#367eaa'),(.45,'#244e82'),(.72,'#172f5a'),(1,'#0c1939')])
rgb=np.where(m[:,:,None],landc(np.nan_to_num(F)/8500)[:,:,:3],seac(-np.nan_to_num(F)/10500)[:,:,:3]);rgb[np.isnan(F)]=[.36,.73,.78]
# Subtle relief at continental scale, never used as numeric data.
gy,gx=np.gradient(ndimage.gaussian_filter(np.nan_to_num(F),1.2));shade=np.clip((gx-gy)/700,-.17,.17)
rgb=np.clip(rgb*(1+shade[:,:,None]),0,1)
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
fig=plt.figure(figsize=(15,9),facecolor='#f6f3ec')
fig.text(.05,.955,'LIVS  |  世界の標高・水深候補 01',size=24,weight='bold',color='#173c47')
fig.text(.05,.918,'R04の輪郭・7大陸・5大洋を保持  •  海面基準 0 m  •  設計段階の比較用地形',size=13,color='#536b70')
ax=fig.add_axes([.05,.19,.90,.68]);ax.imshow(rgb,extent=[-180,180,-90,90],interpolation='nearest',aspect='equal')
ax.set_xticks(np.arange(-180,181,60));ax.set_yticks(np.arange(-90,91,30));ax.set_xlim(-180,180);ax.set_ylim(-90,90);ax.tick_params(labelsize=9,color='#617c82');ax.grid(alpha=.16,color='white',linewidth=.7)
for label,x,y in [('C1',69,49),('C2',17,57),('C3',7,1),('C4',-99,48),('C5',-56,-9),('C6',88,-29),('C7',-6,-80)]:
    ax.text(x,y,label,ha='center',va='center',fontsize=12,weight='bold',color='#243339',path_effects=[withStroke(linewidth=3,foreground='#ffffffb0')])
for x,y,tx,ty,t in [(82,32,61,9,'G01  8,500m'),(130,25,138,-1,'G02  −10,500m')]:
    ax.scatter([x],[y],s=32,facecolor='#ffdc82',edgecolor='#2b3034',zorder=6);ax.annotate(t,(x,y),(tx,ty),fontsize=11,color='white',bbox=dict(boxstyle='round,pad=.3',fc='#183a49',ec='none',alpha=.94),arrowprops=dict(arrowstyle='-',color='white',lw=1.2),zorder=7)
ax.text(-175,-86,'C7：基盤面候補（氷厚・氷床面は未算定）',fontsize=9,color='#183a49',bbox=dict(fc='#f6f3ece8',ec='none',pad=3))
for left,cmap,lo,hi,ticks,label in [(0.07,landc,0,8500,[0,1000,2500,4500,6500,8500],'陸地標高 m'),(.52,seac,0,10500,[0,1000,3000,5000,8000,10500],'海の水深 m')]:
    bx=fig.add_axes([left,.115,.39,.021]);cb=fig.colorbar(plt.cm.ScalarMappable(norm=colors.Normalize(lo,hi),cmap=cmap),cax=bx,orientation='horizontal',ticks=ticks);cb.ax.tick_params(labelsize=9);bx.set_title(label,fontsize=11,loc='left',pad=5)
fig.text(.05,.035,'原本3,000×1,500の等積格子から表示用投影。内陸水域の水位は未確定。河川・湖・氷床・気候・国境・実ゲーム地形は次工程。',fontsize=10,color='#536b70')
fig.savefig(P/'LIVS-WORLD-ELEVATION-01.png',dpi=140,facecolor=fig.get_facecolor());plt.close(fig)
print(json.dumps({k:v for k,v in stats.items() if k not in ['anchors','source_hashes']},ensure_ascii=False))

# Compact indexed-color review image; numeric raster is not quantized to color.
from PIL import Image
p=P/'LIVS-WORLD-ELEVATION-01.png'
Image.open(p).convert('RGB').quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(p,optimize=True)
