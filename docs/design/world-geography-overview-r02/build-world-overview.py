import json, math, pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import matplotlib.patheffects as pe
from matplotlib.lines import Line2D

root=pathlib.Path(__file__).parent
landpath=root/"landmask-r04-rle.json"
if not landpath.exists(): landpath=root.parent/"world-map-draft-r04"/"landmask-r04-rle.json"
r=json.loads(landpath.read_text())
zonepath=root/"zones.json"
if not zonepath.exists(): zonepath=root.parent/"world-geography-structure-r01"/"zones.json"
zones=json.loads(zonepath.read_text())
w,h=r["width"],r["height"]
land=np.zeros((h,w),np.uint8)
for j,row in enumerate(r["rows"]):
    for a,b in row: land[j,a:b]=1
def is_land(lon,lat):
    x=int((lon+180)/360*w); y=int((1-math.sin(math.radians(lat)))*h/2)
    return bool(land[min(h-1,max(0,y)),min(w-1,max(0,x))])
# IDs are design labels, not names or boundaries. O1 wraps the seam.
oceans=[
 ("O1","東西大洋",157,0),("O1","東西大洋",-145,0),
 ("O2","大陸間大洋",-39,34),("O3","南東大洋",65,-10),
 ("O4","北極大洋",10,83),("O5","南極大洋",-115,-66)]
continents=[
 ("C1",87,45.29,"南部高山・北側高原／内陸盆地・湖沼／多様な東岸"),
 ("C2",20.52,51.26,"北方氷食地形／中部河川平野／南部山地・内海"),
 ("C3",7.8,6.51,"東部地溝帯・湖／中央熱帯流域／北乾燥・南草原"),
 ("C4",-100.44,46.05,"西高山・盆地／中央大平原と河川網／東古い山地"),
 ("C5",-56.64,-10.99,"西長大山脈／北中央熱帯流域／東高原・南氷河地形"),
 ("C6",88.32,-28.51,"内陸乾燥盆地・古い高原／東山地／沿岸生活圏"),
 ("C7",-6,-85.81,"内陸氷床／氷床下の山地・谷／沿岸露岩・棚氷")]
checks=[{"id":i,"lon":lo,"lat":la,"on_water":not is_land(lo,la)} for i,n,lo,la in oceans]
assert all(v["on_water"] for v in checks)
jcheck=[{"id":i,"lon":lo,"lat":la,"on_land":is_land(lo,la)} for i,lo,la,_ in continents]
assert all(v["on_land"] for v in jcheck)
(root/"overview.json").write_text(json.dumps({"status":"配置・分類候補。面積、海域境界、標高、海底水深、国境は未確定","land_ref":"cecfa2b76f1e8fdc22c22e9dbcaf30b1b5671ffb","zones_ref":"1136f795ee7aecf12716b99cb79ca2ece58a9c0f","oceans":oceans,"continents":continents,"checks":checks+jcheck,"land_percent":float(land.mean()*100)},ensure_ascii=False,indent=2))
reg=FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
bold=FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc")
plt.rcParams["svg.fonttype"]="path"
fig=plt.figure(figsize=(16,11.2),facecolor="#f5f6f2")
fig.text(.05,.953,"LIVS  |  WORLD 地理構成 02",fontproperties=bold,fontsize=26,color="#192e38")
fig.text(.05,.917,"7大陸の採用方針 ＋ 5大洋の配置候補　　R04陸海原本を維持",fontproperties=reg,fontsize=15,color="#4b6870")
ax=fig.add_axes([.05,.36,.90,.52],facecolor="#d6e7ef")
lon=(np.arange(w)+.5)*360/w-180
lat=np.degrees(np.arcsin(1-(np.arange(h)+.5)*2/h))
lon=np.r_[-180,lon,180];lat=np.r_[90,lat,-90]
display=np.pad(land,((1,1),(1,1)),mode="edge")
ax.contourf(lon,lat,display,levels=[.5,1.5],colors=["#d9ddc6"],antialiased=True)
ax.contour(lon,lat,display,levels=[.5],colors=["#778b83"],linewidths=.32)
# use full geographic lat/long to show polar ocean without equal-area compression
ax.set_xlim(-180,180);ax.set_ylim(-90,90);ax.set_aspect("equal")
ax.set_xticks(np.arange(-180,181,30));ax.set_yticks(np.arange(-90,91,30))
ax.grid(alpha=.2,color="#7b9caa",lw=.5)
ax.tick_params(labelsize=9,colors="#667f86",length=0,pad=4)
for s in ax.spines.values(): s.set_edgecolor("#92a3a6")
ax.set_xlabel("経度・緯度（度）／正距円筒図：面積の比較には使わない",fontproperties=reg,fontsize=10,labelpad=5)
colors={"young":"#b65b3e","old":"#887044","rift":"#816c9c","ocean":"#296e9f"}
for f in zones["features"]:
    a=np.asarray(f["points"])
    ax.plot(a[:,0],a[:,1],color=colors[f["type"]],lw=2.3 if f["type"]!="ocean" else 1.7,ls="--" if f["type"] in ("rift","ocean") else "-",zorder=4,solid_capstyle="round")
for i,lo,la,_ in continents:
    ax.text(lo,la,i,ha="center",va="center",fontsize=14,fontweight="bold",color="#263a33",zorder=6,path_effects=[pe.withStroke(linewidth=3,foreground="#e9eadb")])
for i,n,lo,la in oceans:
    ax.text(lo,la,f"{i}  {n}",ha="center",va="center",fontproperties=bold,fontsize=13,color="#275777",zorder=6,path_effects=[pe.withStroke(linewidth=3,foreground="#d6e7ef")])
# Explicit legend outside map, no invented province or ocean boundary
legend=[Line2D([0],[0],color=colors[t],lw=2,ls="--" if t in ("rift","ocean") else "-",label=label) for t,label in [("young","新しい山地"),("old","古い高地"),("rift","隆起・断裂帯"),("ocean","海溝候補")]]
fig.legend(handles=legend,loc="lower left",bbox_to_anchor=(.05,.296),ncol=4,frameon=False,prop=FontProperties(fname=reg.get_file(),size=11),borderaxespad=0)
fig.text(.05,.27,"大陸ごとの地形方針（詳細地形は未生成）",fontproperties=bold,fontsize=16,color="#192e38")
for k,(i,lo,la,desc) in enumerate(continents):
    col=k%2; row=k//2; x=.05+col*.47; y=.233-row*.052
    fig.text(x,y,i,fontproperties=bold,fontsize=13,color="#315547")
    fig.text(x+.040,y,desc,fontproperties=reg,fontsize=11,color="#2b3e3e")
fig.text(.05,.023,"海域名は仮の位置ラベル。境界・実水深・標高・流域は未確定。O1は地図の左右端でつながる同じ大洋。",fontproperties=reg,fontsize=10,color="#506a70")
fig.savefig(root/"LIVS-WORLD-OVERVIEW-02.png",dpi=155,facecolor=fig.get_facecolor())
fig.savefig(root/"LIVS-WORLD-OVERVIEW-02.svg",facecolor=fig.get_facecolor())
print(json.dumps({"ocean_checks":checks,"land_checks":jcheck,"land_pct":float(land.mean()*100)},ensure_ascii=False))
