from pathlib import Path
import json,numpy as np,matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.collections import LineCollection
from PIL import Image
D=Path(__file__).resolve().parent; read=lambda n:json.loads((D/n).read_text())
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
a=np.load(D.parent/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index'];H,W=a.shape
la=np.linspace(89.9,-89.9,700);lo=np.linspace(-179.94,179.94,1400)
iy=((1-np.sin(np.radians(la)))*H/2).astype(int).clip(0,H-1);ix=((lo+180)*W/360).astype(int).clip(0,W-1);g=a[np.ix_(iy,ix)]
p=np.empty(g.shape+(3,),dtype=np.float32);p[:]=[.89,.93,.96];p[g>0]=[.91,.90,.85]
edge=((g!=np.roll(g,1,axis=0))|(g!=np.roll(g,1,axis=1)))&(g>0);p[edge]*=.80
T={r['hub_id']:r for r in read('transport-terminals.json')}
roads=read('road-corridors.json');seas=read('sea-corridors.json');rails=read('rail-corridor-candidates.json');airs=read('air-link-candidates.json')
R={r['id']:r for r in roads}
def xy(c):
 y,x=divmod(c,W);return [(x+.5)*360/W-180,np.degrees(np.arcsin(1-(y+.5)*2/H))]
def split(coords):
 arr=[];last=[]
 for i,p in enumerate(coords):
  if last and abs(p[0]-last[-1][0])>180:
   if len(last)>1:arr.append(last)
   last=[]
  last.append(p)
 if len(last)>1:arr.append(last)
 return arr
def great_circle(c,d):
 p,q=np.radians(xy(c)),np.radians(xy(d))
 def vector(x):lon,lat=x;return np.array([np.cos(lat)*np.cos(lon),np.cos(lat)*np.sin(lon),np.sin(lat)])
 u,v=vector(p),vector(q);ang=np.arccos(np.clip(u@v,-1,1));vls=[]
 for t in np.linspace(0,1,40):
  w=(np.sin((1-t)*ang)*u+np.sin(t*ang)*v)/max(np.sin(ang),1e-10)
  if ang<1e-8:w=u
  vls.append([np.degrees(np.arctan2(w[1],w[0])),np.degrees(np.arctan2(w[2],np.hypot(w[0],w[1])))])
 return split(vls)
def lines(paths):
 return [line for cells in paths for line in split([xy(c) for c in cells])]
fig,axes=plt.subplots(2,2,figsize=(15,9.5),dpi=155,facecolor='#F5F4F0')
fig.subplots_adjust(left=.035,right=.965,top=.85,bottom=.095,hspace=.20,wspace=.045)
fig.text(.035,.955,'LIVS ｜ 4方式の主要交通網候補',fontsize=25,fontweight='bold',color='#25394B')
fig.text(.035,.912,'172国・356都市拠点  ｜  地理候補グラフで全都市が連結　（実施設・実運行未確定）',fontsize=13,color='#596975')
configs=[
 ('道路：510回廊','352都市の陸上端点／352回廊は国境通過',lines([q['path_turn_cells'] for q in roads]),'#976A44',[r['coord'] for r in T.values()]),
 ('鉄道：383回廊の比較候補','需要・粗い高低差・距離から選別（道路の参照線）',lines([R[q['road_corridor_reference']]['path_turn_cells'] for q in rails]),'#477E75',[]),
 ('海路：163回廊','117港候補／陸・海のセルを分離して確認',lines([q['path_turn_cells'] for q in seas]),'#376EA3',[xy(t['port_ocean_cell']) for t in T.values() if t['selected_sea_terminal']]),
 ('航空：240リンク','168空港立地候補／大円距離（航路認定ではない）',[l for q in airs for l in great_circle(q['from_airport_cell'],q['to_airport_cell'])],'#9068A8',[xy(t['airport_cell']) for t in T.values() if t['selected_air_terminal']])]
for ax,(title,subtitle,segments,color,pts) in zip(axes.flat,configs):
 ax.imshow(p,extent=(-180,180,-90,90),aspect='auto');ax.add_collection(LineCollection(segments,colors=color,linewidths=.75,alpha=.9))
 if pts:
  pts=np.array(pts);ax.scatter(pts[:,0],pts[:,1],s=5,c=color,edgecolors='none',alpha=.9)
 ax.set_xlim(-180,180);ax.set_ylim(-76,83);ax.set_xticks([]);ax.set_yticks([]);ax.spines[:].set_visible(False)
 ax.set_title(title+'\n'+subtitle,loc='left',fontsize=12,color='#25394B',pad=6)
fig.text(.035,.047,'※ 地形・海陸・都市位置から探索した概略線、鉄道は選別候補、航空は距離のみ。法的通行・建設・運航・容量は別工程。',fontsize=11,color='#596975')
path=D/'LIVS-WORLD-TRANSPORT-01.png';fig.savefig(path,dpi=155);plt.close(fig);Image.open(path).convert('RGB').quantize(colors=256).save(path,optimize=True)
