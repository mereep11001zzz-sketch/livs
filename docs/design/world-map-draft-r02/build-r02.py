import json,math,os
import numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Polygon,Rectangle
from matplotlib.lines import Line2D
from pathlib import Path
OUT=Path(__file__).parent
d=json.loads((OUT/'../world-map-draft-r01/world-map-draft-01.json').read_text())
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP';plt.rcParams['axes.unicode_minus']=False;plt.rcParams['svg.fonttype']='none'
# Preserve prior geometry; connector is separate so the geographic division of C1/C2 is not inferred from shape.
neck=[[.153,.272],[.165,.270],[.163,.253],[.161,.242],[.165,.229],[.163,.209],[.153,.208],[.151,.222],[.154,.237],[.151,.249]]
# Three irregular small islands in the passage, separate from either mainland; each is a design placeholder.
def island(x,y,rx,ry,phase):
    a=np.linspace(0,2*np.pi,12,endpoint=False);r=1+.12*np.sin(3*a+phase)+.08*np.cos(5*a+phase)
    return np.c_[x+rx*r*np.cos(a),y+ry*r*np.sin(a)].tolist()
chain=[island(-.627,.128,.0042,.0050,1),island(-.580,.133,.0021,.0030,2),island(-.537,.146,.0030,.0042,3)]
W,H=3000,1500
def raster(p):
    im=Image.new('L',(W,H),0); ImageDraw.Draw(im).polygon([((x+1)*W/2,(1-y)*H/2) for x,y in p],fill=1); return np.asarray(im,dtype=bool)
m={k:raster(p) for k,p in d["continents"].items()}
base=np.logical_or.reduce(list(m.values())+[raster(p) for p in d["islands"]])
n=raster(neck)
assert (n&m['C1']).any() and (n&m['C2']).any()
assert not (n & np.logical_or.reduce([m[k] for k in m if k not in ('C1','C2')])).any()
land=base|n
accepted=[]
for p in chain:
    a=raster(p)
    if (ndimage.binary_dilation(a)&land).any():continue
    land|=a;accepted.append(p)
assert len(accepted)==3, len(accepted)
lab,count=ndimage.label(land,structure=np.ones((3,3),int))
def component(k):
    vals=lab[m[k]];return int(np.bincount(vals).argmax())
comps={k:component(k) for k in m}
assert comps['C1']==comps['C2'] and comps['C2']!=comps['C3'] and comps['C4']!=comps['C5']
land_pct=land.mean()*100
assert 35<=land_pct<=40
d.update(status="relative continent placement approved; connection pattern approved; geometry is a candidate, no final coastline",radius_design_km=1250,connections={"C1_C2":{"type":"isthmus","polygon":neck},"C2_C3":{"type":"open_strait"},"C4_C5":{"type":"island_strait","island_polygons":accepted}},land_pct_sampled_r02=float(land_pct),mainland_connection_components=comps)
# Explicit layering preserves legacy fields but identifies the composed geometry that readers must use.
d["composition_contract"]=json.loads("{\"schema_version\":\"r02-layered-1\",\"baseline_revision\":\"WORLD MAP DRAFT 01\",\"effective_revision\":\"WORLD MAP DRAFT 02\",\"geometry_operation\":\"union\",\"baseline_geometry\":[\"/continents/*\",\"/islands/*\"],\"addition_geometry\":[\"/connections/C1_C2/polygon\",\"/connections/C4_C5/island_polygons/*\"],\"effective_land_pct\":\"/land_pct_sampled_r02\",\"baseline_land_pct\":\"/land_pct_sampled\",\"baseline_only_metrics\":[\"/mainland_overlap_pixels\",\"/mainland_pct_of_surface_sampled\"],\"effective_components\":\"/mainland_connection_components\",\"component_expectations\":{\"connected_pairs\":[[\"C1\",\"C2\"]],\"separate_pairs\":[[\"C2\",\"C3\"],[\"C4\",\"C5\"]],\"new_distinct_island_count\":3},\"limits\":\"Schematic land topology only; separation does not establish navigable water, depth or routes. Components are raster labels, not stable geographic IDs.\"}")
(OUT/'world-map-draft-02.json').write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')))
print("Land:",land_pct,"components:",comps,"added islands:",len(accepted),"added land:",(land&~base).mean()*100)
bg='#f3f1e8'; ocean='#d7e4e7'; grid='#a6b9bf'; ink='#263d40'; pale='#5e7271'; coastal='#56796f';orange='#bd7238'; marine='#2d7296'
cols={'C1':'#8aa993','C2':'#a3ad7d','C3':'#b0a57d','C4':'#8eabb0','C5':'#9eb78f','C6':'#c0b485','C7':'#eaf0ed'}
fig=plt.figure(figsize=(12,10.8),dpi=160,facecolor=bg)
fig.text(.065,.955,'LIVS  |  大陸間のつながり',fontsize=29,weight='bold',color=ink)
fig.text(.065,.922,f'WORLD MAP DRAFT 02   /   半径 1,250 km（設計基準）・陸地 {land_pct:.2f}% / 海 {100-land_pct:.2f}%',fontsize=13,color=pale)
def draw(ax,limits,labels,zoom=False):
    ax.set_facecolor(ocean)
    for k,p in d['continents'].items():ax.add_patch(Polygon(p,closed=True,facecolor=cols[k],edgecolor=coastal,linewidth=1.05))
    for p in d['islands']:ax.add_patch(Polygon(p,closed=True,facecolor='#98aa8b',edgecolor=coastal,lw=.8))
    ax.add_patch(Polygon(neck,closed=True,facecolor=orange,edgecolor=ink,lw=.9,zorder=4))
    for p in accepted:ax.add_patch(Polygon(p,closed=True,facecolor='#dac08e',edgecolor=ink,lw=.9,zorder=4))
    ax.set_xlim(*limits[:2]);ax.set_ylim(*limits[2:]);ax.set_aspect(.5)
    if zoom:ax.set_xticks([]);ax.set_yticks([])
    else:
        for deg in [-60,-30,0,30,60]:ax.axhline(math.sin(math.radians(deg)),color=grid,lw=.65,alpha=.8,ls='--' if not deg else '-')
        for deg in range(-180,181,60):ax.axvline(deg/180,color=grid,lw=.65,alpha=.7)
        ax.set_xticks(np.arange(-180,181,60)/180,[f'{abs(i)}°'+('W' if i<0 else 'E' if i>0 else '') for i in range(-180,181,60)])
        ax.tick_params(length=0,labelsize=10,colors=pale); ax.set_yticks([])
    for k,(x,y) in labels.items():ax.text(x,y,k,ha='center',va='center',fontsize=16,weight='bold',color=ink,bbox=dict(facecolor=bg,alpha=.88,edgecolor='none',boxstyle='round,pad=.2'),zorder=6)
    for s in ax.spines.values():s.set_color(grid)
labels={'C1':(.30,.59),'C2':(.135,.035),'C3':(.60,-.27),'C4':(-.67,.48),'C5':(-.67,-.21),'C6':(-.027,-.48),'C7':(.05,-.944)}
a=fig.add_axes([.065,.48,.87,.415]);draw(a,(-1,1,-1,1),labels)
for x,y,w,h in [(-.73,.07,.25,.14),(.09,.015,.36,.31)]:
    a.add_patch(Rectangle((x,y),w,h,fill=False,edgecolor=ink,lw=1.4,ls='--',zorder=7))
a.text(-.79,.27,'B',weight='bold',color=ink,fontsize=13,bbox=dict(facecolor=bg,edgecolor='none',pad=2));a.text(.48,.325,'A',weight='bold',color=ink,fontsize=13,bbox=dict(facecolor=bg,edgecolor='none',pad=2))
# use larger local panels for readability
x1=fig.add_axes([.065,.165,.44,.265]);draw(x1,(.06,.45,.005,.34),{'C1':(.11,.312),'C2':(.10,.098),'C3':(.417,.085)},True)
x1.set_title('A　地峡と海峡（C1・C2・C3）',fontsize=14,weight='bold',color=ink,pad=10)
# arrows show schematic direction of interchange, not transport infrastructure or precise routes
x1.annotate('',xy=(.158,.202),xytext=(.158,.283),arrowprops=dict(arrowstyle='<->',color=ink,lw=2.1),zorder=8)
x1.annotate('地峡',xy=(.159,.239),xytext=(.205,.286),arrowprops=dict(arrowstyle='-',color=ink,lw=1),color=ink,fontsize=12,zorder=8,bbox=dict(facecolor=bg,edgecolor='none',pad=2))
x1.annotate('',xy=(.398,.067),xytext=(.334,.09),arrowprops=dict(arrowstyle='<->',color=marine,lw=2.1,linestyle='--'),zorder=8)
x1.annotate('海峡',xy=(.364,.08),xytext=(.35,.195),arrowprops=dict(arrowstyle='-',color=marine,lw=1.1),color=marine,fontsize=12,zorder=8,bbox=dict(facecolor=bg,edgecolor='none',pad=2))
x2=fig.add_axes([.53,.165,.405,.265]);draw(x2,(-.73,-.46,.055,.23),{'C4':(-.64,.20),'C5':(-.64,.077)},True)
x2.set_title('B　島々が連なる海峡（C4・C5）',fontsize=14,weight='bold',color=ink,pad=10)
x2.annotate('',xy=(-.58,.102),xytext=(-.58,.158),arrowprops=dict(arrowstyle='<->',color=marine,lw=2.1,linestyle='--'),zorder=8)
x2.annotate('群島',xy=(-.580,.133),xytext=(-.501,.174),arrowprops=dict(arrowstyle='-',color=ink,lw=1),color=ink,fontsize=12,zorder=8,bbox=dict(facecolor=bg,edgecolor='none',pad=2))
fig.legend(handles=[Line2D([0],[0],color=orange,lw=6,label='地峡の候補範囲'),Line2D([0],[0],color=marine,lw=2,ls='--',label='海上の交流方向（概念）'),Line2D([0],[0],marker='o',color='none',markerfacecolor='#dac08e',markeredgecolor=ink,label='群島候補')],loc='lower center',bbox_to_anchor=(.5,.092),ncol=3,frameon=False,fontsize=12,labelcolor=ink)
fig.text(.065,.060,'位置関係・接続方式は採用済み。地峡・島の輪郭、正確な幅、航路、地質、国境・地名は設計ラフ。',fontsize=11,color=pale)
fig.text(.065,.036,'同一の地図原本で陸地割合・接続を再計測。陸続きと海峡の違いを検証した模式図（実ゲームではない）。',fontsize=10,color=pale)
fig.savefig(OUT/'LIVS-WORLD-DRAFT-02.png',facecolor=bg);fig.savefig(OUT/'LIVS-WORLD-DRAFT-02.svg',facecolor=bg)
