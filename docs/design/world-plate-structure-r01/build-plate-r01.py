from pathlib import Path
import json
import numpy as np
from scipy.ndimage import label
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from matplotlib.font_manager import FontProperties
import matplotlib.patheffects as pe
ROOT=Path(__file__).resolve().parent
d=json.loads((ROOT/"plate-draft.json").read_text())
def related(local,relative):
    a=ROOT/local
    return a if a.exists() else ROOT.parent/relative
zones=json.loads(related("zones.json","world-geography-structure-r01/zones.json").read_text())["features"]+d["additional_guide_zones"]
r=json.loads(related("landmask-r04-rle.json","world-map-draft-r04/landmask-r04-rle.json").read_text())
land=np.zeros((r["height"],r["width"]),np.uint8)
for j,row in enumerate(r["rows"]):
    for a,b in row: land[j,a:b]=1
for z in d["additional_guide_zones"]:
    for (x,y),(u,v) in zip(z["points"],z["points"][1:]):
        for t in np.linspace(0,1,101):
            lon,lat=x+(u-x)*t,y+(v-y)*t
            ix=int((lon+180)/360*r["width"]);iy=int((1-np.sin(np.deg2rad(lat)))*r["height"]/2)
            assert not land[iy,ix],(z["id"],lon,lat)
def vec(lon,lat):
    a,b=np.deg2rad(lon),np.deg2rad(lat)
    return np.array([np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)]).T
def east(lon):
    a=np.deg2rad(lon);return np.array([-np.sin(a),np.cos(a),0])
def north(lon,lat):
    a,b=np.deg2rad([lon,lat]);return np.array([-np.sin(b)*np.cos(a),-np.sin(b)*np.sin(a),np.cos(b)])
seed_ids=np.array([int(s["plate"][1:])-1 for s in d["source_seeds"]])
seed_xyz=np.array([vec(*s["xy"]) for s in d["source_seeds"]])
groups=[seed_xyz[seed_ids==i] for i in range(11)]
grid=np.zeros((180,360),np.uint8)
for y in range(180):
    pos=vec(np.arange(360)-179.5,np.full(360,y-89.5))
    grid[y]=seed_ids[np.argmax(pos@seed_xyz.T,axis=1)]
saved=np.full_like(grid,255)
for y,row in enumerate(d["grid"]["rows"]):
    for a,b,p in row:
        assert (saved[y,a:b]==255).all()
        saved[y,a:b]=p-1
assert np.array_equal(grid,saved),np.count_nonzero(grid!=saved)
def connected_count(a):
    seen=np.zeros(a.shape,bool);count=0
    for y,x in zip(*np.where(a)):
        if seen[y,x]:continue
        count+=1; q=[(y,x)];seen[y,x]=True
        for yy,xx in q:
            for yy2,xx2 in [(yy,(xx-1)%360),(yy,(xx+1)%360),(yy-1,xx),(yy+1,xx)]:
                if 0<=yy2<180 and a[yy2,xx2] and not seen[yy2,xx2]:
                    seen[yy2,xx2]=True;q.append((yy2,xx2))
    return count
assert all(connected_count(grid==i)==1 for i in range(11))
omega=np.array([d["rotation_vectors_scaled"][f"P{i+1:02}"] for i in range(11)])
colors={"convergent":"#a84439","divergent":"#216e93","transform_candidate":"#80629a","weak":"#8e8b88"}
segments={k:[] for k in colors}
adj={}
def edge_type(a,b,lo,la,segment):
    if a==b:return
    a,b=sorted([int(a),int(b)])
    p=vec(lo,la)
    sa=groups[a][np.argmax(groups[a]@p)]
    sb=groups[b][np.argmax(groups[b]@p)]
    n=sb-sa;n-=np.dot(n,p)*p;n/=np.linalg.norm(n)
    dv=np.cross(omega[b]-omega[a],p)
    dn=float(np.dot(dv,n));dt=float(np.dot(dv,np.cross(p,n)))
    c="convergent" if dn<-.2 else "divergent" if dn>.2 else "transform_candidate" if abs(dt)>.2 else "weak"
    segments[c].append(segment)
    key=f"P{a+1:02}-P{b+1:02}"
    adj.setdefault(key,{k:0 for k in colors})[c]+=1
for y in range(180):
    for x in range(360):
        edge_type(grid[y,x],grid[y,(x+1)%360],x-179,y-89.5,[(x-179,y-90),(x-179,y-89)])
        if y<179:edge_type(grid[y,x],grid[y+1,x],x-179.5,y-89,[(x-180,y-89),(x-179,y-89)])
assert adj==d["checks"]["boundaryAdjacencyCounts"]
# Independent recreation of guide normal motion and side assignments.
gchecks=[]
for gid,left,right in d["guides"]:
    points=next(z["points"] for z in zones if z["id"]==gid)
    li,ri=int(left[1:])-1,int(right[1:])-1
    vals=[];correct=0
    for (x,y),(u,w) in zip(points,points[1:]):
        for t in np.arange(1,20)/20:
            lo,la=x+(u-x)*t,y+(w-y)*t
            dx=(u-x)*np.cos(np.deg2rad(la));dy=w-y;L=np.hypot(dx,dy)
            n=(-dy*east(lo)+dx*north(lo,la))/L
            p=vec(lo,la)
            a=(lo-dy/L*1.4/np.cos(np.deg2rad(la)),la+dx/L*1.4)
            b=(lo+dy/L*1.4/np.cos(np.deg2rad(la)),la-dx/L*1.4)
            correct+=int(seed_ids[np.argmax(seed_xyz@vec(*a))]==li and seed_ids[np.argmax(seed_xyz@vec(*b))]==ri)
            vals.append(float(np.dot(np.cross(omega[li]-omega[ri],p),n)))
    expected=all(v>0 for v in vals) if gid=="G04" or gid.startswith("G11") else all(v<0 for v in vals)
    assert correct==len(vals) and expected
    gchecks.append([gid,correct,len(vals),round(min(vals),3),round(max(vals),3)])
print("grid exact; 11 connected regions; 27 adjacencies:",gchecks)
# Static review figure. Coast is R04 at original resolution, grid is a 1-degree conceptual partition.
reg=FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
bold=FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc")
fig=plt.figure(figsize=(16,9.7),facecolor="#f5f6f2")
fig.text(.045,.946,"LIVS  |  プレート領域候補 01",fontproperties=bold,fontsize=25,color="#182f38")
fig.text(.045,.903,"11の広域プレート候補・R04海岸線・検証用の相対運動",fontproperties=reg,fontsize=15,color="#4d686f")
ax=fig.add_axes([.045,.23,.91,.62])
palette=["#e0dfb6","#f4d6b7","#b9d9cf","#cbdcbc","#c3d9e7","#ecd2cc","#d9cce9","#d6dfe3","#c7dfea","#bfd4e8","#f0d4b4"]
ax.imshow(grid,extent=(-180,180,-90,90),origin="lower",interpolation="nearest",cmap=ListedColormap(palette),vmin=-.5,vmax=10.5)
nw,nh=r["width"],r["height"];lo=(np.arange(nw)+.5)*360/nw-180;la=np.degrees(np.arcsin(1-(np.arange(nh)+.5)*2/nh))
lo=np.r_[-180,lo,180];la=np.r_[90,la,-90];display=np.pad(land,((1,1),(1,1)),mode="edge")
ax.contourf(lo,la,display,levels=[.5,1.5],colors=["#203d34"],alpha=.11)
ax.contour(lo,la,display,levels=[.5],colors=["#455952"],linewidths=.65,zorder=2)
for c,ss in segments.items():
    ax.add_collection(LineCollection(ss,colors=colors[c],linewidths=1.8 if c in ("convergent","divergent") else 1.3,zorder=3,linestyles="solid" if c in ("convergent","divergent") else "dashed"))
labels=[("P01",86,55),("P02",80,12),("P03",0,12),("P04",38,-7),("P05",-99,45),("P06",-56,-12),("P07",90,-25),("P08",0,-75),("P09",159,2),("P09",-151,3),("P10",-108,-23),("P11",-99,12)]
for name,x,y in labels:
    assert grid[int(y+90),int(x+180)]==int(name[1:])-1,(name,x,y,grid[int(y+90),int(x+180)])
    ax.text(x,y,name,fontsize=13,fontweight="bold",color="#253e41",ha="center",va="center",path_effects=[pe.withStroke(linewidth=3,foreground="#f6f7f2")],zorder=5)
for gid,pos in {"G01":(82,32),"G02":(139,35),"G04":(19,2),"G10":(-85,-19),"G11N":(-36,35),"G11M":(-38.5,20),"G11S":(-15,-25)}.items():
    f=next(f for f in zones if f["id"]==gid)
    a=np.asarray(f["points"])
    ax.plot(a[:,0],a[:,1],color="#1f3237",lw=1.1,ls=":",zorder=4)
    x,y=pos
    ax.text(x+3,y+3,gid,fontsize=10,fontweight="bold",color="#182c33",ha="left",va="bottom",path_effects=[pe.withStroke(linewidth=2.6,foreground="#f6f7f2")],zorder=6)
ax.set(xlim=(-180,180),ylim=(-90,90),xticks=np.arange(-180,181,30),yticks=np.arange(-90,91,30))
ax.tick_params(labelsize=9,colors="#52666d",length=0);ax.grid(color="#f5f5f5",lw=.45,alpha=.65)
for s in ax.spines.values():s.set_color("#82969a")
fig.legend(handles=[Line2D([0],[0],color=colors[c],lw=2,ls="solid" if c in ("convergent","divergent") else "--",label=l) for c,l in [("convergent","収束候補"),("divergent","発散候補"),("transform_candidate","横ずれ候補"),("weak","相対移動が小さい")]]+[Line2D([0],[0],color="#1f3237",lw=1.2,ls=":",label="地形骨格の照合線")],loc="lower left",bbox_to_anchor=(.045,.165),ncol=5,frameon=False,prop=FontProperties(fname=reg.get_file(),size=12))
fig.text(.045,.125,"検証した7つの地形・海嶺骨格",fontproperties=bold,fontsize=15,color="#192e38")
fig.text(.045,.083,"G01 衝突山地：95/95　　G02 島弧・海溝：76/76　　G04 地溝帯：114/114　　G10 海溝：76/76　　G11 大陸間海嶺：209/209",fontproperties=reg,fontsize=11,color="#344c53")
fig.text(.045,.035,"全64,800セルを11領域に分割。粗い1°グリッドの設計候補であり、地質年代・海底深度・精密境界は未確定。",fontproperties=reg,fontsize=10,color="#526b70")
fig.savefig(ROOT/"LIVS-PLATE-DRAFT-01.png",dpi=145,facecolor=fig.get_facecolor())
