import math,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from scipy.ndimage import label
from matplotlib.lines import Line2D
import matplotlib.patheffects as pe

root=Path(__file__).parent
d=json.loads((root/"g01-sections.json").read_text())
p=root/"landmask-r04-rle.json"
if not p.exists():p=root.parent/"world-map-draft-r04"/"landmask-r04-rle.json"
r=json.loads(p.read_text())
w,h=r["width"],r["height"]
land=np.zeros((h,w),bool)
for y,rs in enumerate(r["rows"]):
    for a,b in rs:land[y,a:b]=True
def cell(lo,la):return (int((1-math.sin(math.radians(la)))*h/2),int((lo+180)/360*w))
labels,_=label(~land)
parents={}
def find(i):
    while i in parents:i=parents[i]
    return i
for y in range(h):
    a,b=int(labels[y,0]),int(labels[y,-1])
    if a and b:
        a,b=find(a),find(b)
        if a!=b:parents[max(a,b)]=min(a,b)
ocean=find(int(labels[cell(170,0)]))
for s,b,q in zip(d["specs"],d["bounds"],d["checks"]):
    x,z=np.array(s["points"]).T
    assert np.all(np.diff(x)>0) and np.all(z[1:-1]>0) and z[0]==z[-1]==0
    assert len(x)-2==q["landKnots"]
    for v in x[1:-1]:
        assert land[cell(s["lon"],b["crestLat"]+math.degrees(v/d["radiusKm"]))]
    for p in ["s","n"]:
        assert land[cell(s["lon"],b[p]["lastLand"])]
        assert find(int(labels[cell(s["lon"],b[p]["firstWater"])]))==ocean
        dst=math.radians(abs(b[p]["edgeLat"]-b["crestLat"]))*d["radiusKm"]
        assert abs(dst-b[p]["distKm"])<0.011
    assert abs(np.max(np.abs(np.diff(z)/(np.diff(x)*10)))-q["maxSectionGradePct"])<0.011
print("All 82 interior control points on land, 8 coastal points bracket connected ocean; 4 profile distances and slopes verified.")
reg=FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
bold=FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc")
fig,axes=plt.subplots(4,1,figsize=(14,11),sharex=True,sharey=True,facecolor="#f6f6f2")
fig.subplots_adjust(left=.105,right=.95,bottom=.14,top=.833,hspace=.45)
fig.text(.065,.947,"LIVS  |  G01 高山帯の南北断面候補",fontproperties=bold,fontsize=25,color="#1a3038")
fig.text(.065,.908,"東経82°を最高峰候補とする　｜　広域断面4本・標高は設計比較値",fontproperties=reg,fontsize=14,color="#52686e")
for ax,s,c in zip(axes,d["specs"],d["checks"]):
    x,z=np.array(s["points"]).T;z/=1000
    ax.set_facecolor("#edf3f3")
    ax.fill_between(x,z,0,color="#c9d0ba",zorder=1)
    for key,color in [("plain","#92c2aa"),("plateau","#b7a3d0")]:
        if s[key]:
            lo,hi=s[key]; xx=np.r_[lo,x[(x>lo)&(x<hi)],hi]
            ax.fill_between(xx,np.interp(xx,x,z),0,color=color,alpha=.9,zorder=2)
    ax.plot(x,z,color="#3f5550",lw=1.8,zorder=3)
    ax.plot([0],[c["maxHeight"]/1000],marker="o",ms=5,color="#a05238",zorder=4)
    ax.annotate(f'{c["maxHeight"]:,} m',xy=(0,c["maxHeight"]/1000),xytext=(12,5),textcoords="offset points",fontsize=11,fontweight="bold",color="#a05238")
    ax.set_title(f'東経{s["lon"]}°　{s["name"]}　　南側平野 {c["plainWidthKm"]} km ／ 北側高原 '+(f'{c["plateauWidthKm"]} km' if c["plateauWidthKm"] else "なし"),fontproperties=bold,fontsize=12,loc="left",pad=6)
    ax.set_xlim(-660,1120);ax.set_ylim(0,9.8);ax.set_yticks([0,3,6,9])
    ax.grid(axis="y",color="#b7c5c5",alpha=.65,lw=.5)
    ax.axvline(0,ls=":",color="#916553",lw=1)
    ax.axhline(0,color="#567c8a",lw=1.2)
    for side in ["top","right"]:ax.spines[side].set_visible(False)
    ax.tick_params(axis="both",colors="#425b64",labelsize=10)
    ax.set_ylabel("標高 (km)",fontproperties=reg,fontsize=11)
axes[-1].set_xticks([-600,-400,-200,0,200,400,600,800,1000])
axes[-1].set_xlabel("山脈の制御点からの南北距離 (km)　南 ←　　　→ 北",fontproperties=reg,fontsize=12,labelpad=8)
fig.legend(handles=[Line2D([0],[0],color="#92c2aa",lw=7,label="南側平野候補"),Line2D([0],[0],color="#b7a3d0",lw=7,label="北側高原候補"),Line2D([0],[0],color="#3f5550",lw=2,label="設計標高断面")],loc="lower left",bbox_to_anchor=(.065,.055),ncol=3,frameon=False,prop=FontProperties(fname=reg.get_file(),size=12))
fig.text(.065,.025,"縦方向を大きく誇張した図。海岸位置はR04陸海基準、形状・標高・河川・地質史は未承認。海底は別工程。",fontproperties=reg,fontsize=10.5,color="#52686e")
fig.savefig(root/"LIVS-G01-SECTIONS-01.png",dpi=150,facecolor=fig.get_facecolor())
