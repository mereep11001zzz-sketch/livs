import json, math
from pathlib import Path
import numpy as np
from scipy.ndimage import label
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib import patheffects as pe
root=Path(__file__).parent
d=json.loads((root/"sea-sections.json").read_text())
p=root/"landmask-r04-rle.json"
if not p.exists():p=root.parent/"world-map-draft-r04"/"landmask-r04-rle.json"
r=json.loads(p.read_text());w,h=r["width"],r["height"]
land=np.zeros((h,w),bool)
for j,row in enumerate(r["rows"]):
    for a,b in row:land[j,a:b]=True
def cell(lo,la):return (int((1-math.sin(math.radians(la)))*h/2),int((lo+180)/360*w))
labels,_=label(~land);parents={}
def find(i):
    while i in parents:i=parents[i]
    return i
for y in range(h):
    a,b=int(labels[y,0]),int(labels[y,-1])
    if a and b:
        a,b=find(a),find(b)
        if a!=b:parents[max(a,b)]=min(a,b)
ocean=find(int(labels[cell(170,0)]))
bmap={b["id"]:b for b in d["bounds"]}
num=0;coasts=0
for s,q in zip(d["specs"],d["checks"]):
    b=bmap[s["id"]];k=math.pi/180*d["radiusKm"]*math.cos(math.radians(s["lat"]))
    assert abs(k-b["kmPerDegree"])<1e-9
    n=0;c=0
    for seg in s["segments"]:
        x,z=np.array(seg).T
        assert np.all(np.diff(x)>0) and np.all(z<=0)
        for xx,zz in seg:
            lo=s["axisLon"]+xx/k;la=s["lat"]
            if zz<0:
                assert find(int(labels[cell(lo,la)]))==ocean
                n+=1
            else:
                assert land[cell(lo-.05,la)]!=land[cell(lo+.05,la)],(s["id"],lo,la)
                c+=1
        # Entire negative-depth profile remains within R04 water at 0.05° sampling
        for xx in np.linspace(x[0]+min(.05*k,(x[-1]-x[0])/4),x[-1]-min(.05*k,(x[-1]-x[0])/4),max(2,int((x[-1]-x[0])/(.05*k)))):
            assert find(int(labels[cell(s["axisLon"]+xx/k,s["lat"])]))==ocean
    assert n==q["waterPoints"]==q["negativePoints"];assert c==q["coastKnots"]
    num+=n;coasts+=c
    assert min(z for seg in s["segments"] for _,z in seg)==q["depthMin"]
print(f"{num} underwater control points connected to ocean; {coasts} coast knots bracket land/water. Continuous sea transects verified.")
reg=FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
bold=FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc")
fig,axes=plt.subplots(4,1,figsize=(14,11),sharex=True,sharey=True,facecolor="#f5f6f2")
fig.subplots_adjust(left=.105,right=.95,bottom=.14,top=.84,hspace=.42)
fig.text(.065,.950,"LIVS  |  海底地形の東西断面候補",fontproperties=bold,fontsize=25,color="#1a3038")
fig.text(.065,.911,"G02を世界最深部の主候補に　｜　海溝・島弧・大陸棚・海嶺の比較",fontproperties=reg,fontsize=14,color="#52686e")
for ax,s,q in zip(axes,d["specs"],d["checks"]):
    ax.set_facecolor("#f1f3f0")
    for run in bmap[s["id"]]["ranges"]:
        if run["land"]:ax.axvspan(run["startKm"],run["endKm"],color="#dbded4",alpha=.95,zorder=0)
    for seg in s["segments"]:
        x,z=np.array(seg).T;z/=1000
        ax.fill_between(x,z,0,color="#accddd",alpha=.81,zorder=1)
        ax.plot(x,z,color="#365a69",lw=1.8,zorder=3)
    ax.axvline(0,ls=":",color="#a15f41",lw=.9,zorder=2)
    ax.axhline(0,color="#577f89",lw=1)
    # Mark the axis rather than claiming every local depth maximum is on that point.
    axis=next((zz for seg in s["segments"] for xx,zz in seg if xx==0),None)
    ax.plot(0,axis/1000,"o",ms=5,color="#a05238",zorder=4)
    ax.annotate(f'{abs(axis):,} m',xy=(0,axis/1000),xytext=(11,5),textcoords="offset points",fontsize=11,fontweight="bold",color="#a05238",path_effects=[pe.withStroke(linewidth=2,foreground="#f1f3f0")])
    title=f'{s["id"]}　{s["name"]}　緯度{abs(s["lat"])}°'+("N" if s["lat"]>0 else "S")
    ax.set_title(title,loc="left",fontproperties=bold,fontsize=12,pad=6)
    for xx,txt in s["labels"]:
        if txt in ("海溝","最深部候補","海嶺・軸谷"):continue
        ax.text(xx,-.65,txt,ha="center",va="top",fontproperties=reg,fontsize=10,color="#345766",zorder=5,path_effects=[pe.withStroke(linewidth=2,foreground="#e4edf0")])
    ax.set_xlim(-980,930);ax.set_ylim(-11.5,.4);ax.set_yticks([0,-3,-6,-9])
    ax.grid(axis="y",color="#b3c6c8",alpha=.7,lw=.5)
    ax.set_ylabel("標高 (km)",fontproperties=reg,fontsize=11)
    for side in ("top","right"):ax.spines[side].set_visible(False)
    ax.tick_params(axis="both",colors="#425b64",labelsize=10)
axes[-1].set_xticks(np.arange(-800,901,200))
axes[-1].set_xlabel("海溝・海嶺候補軸からの経度方向の距離 (km)　西 ←　　　→ 東",fontproperties=reg,fontsize=12,labelpad=8)
fig.legend(handles=[Patch(facecolor="#accddd",label="水域の断面候補"),Patch(facecolor="#dbded4",label="陸域（陸上標高は未指定）"),Line2D([0],[0],color="#365a69",lw=2,label="海底の設計値")],loc="lower left",bbox_to_anchor=(.065,.055),ncol=3,frameon=False,prop=FontProperties(fname=reg.get_file(),size=12))
fig.text(.065,.024,"縦方向を大きく誇張。海面を標高0mとする。水深・海底火山の位置は比較値で、詳細な海底・航路・地質史は未確定。",fontproperties=reg,fontsize=10.5,color="#52686e")
fig.savefig(root/"LIVS-SEAFLOOR-SECTIONS-01.png",dpi=150,facecolor=fig.get_facecolor())
