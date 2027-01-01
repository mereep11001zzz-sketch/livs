from pathlib import Path
import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.colors import ListedColormap
P=Path(__file__).resolve().parent;D=P.parent/'contract/evidence/A-alt78'
font=fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
m=json.loads((D/'grids/meta.json').read_text());w,h,ox,oz,dx=m['width'],m['depth'],m['origin_x'],m['origin_z'],m['resolution_mm']
trace=[json.loads(x) for x in (D/'trace.jsonl').read_text().splitlines()];r=[x for x in trace if x.get('route')]
indices=[0, min(60,len(r)-1), next((i for i,x in enumerate(r) if x['arrival_tick']>=0), len(r)-1)]
known=np.full((h,w),2,np.uint8);fig,axs=plt.subplots(3,1,figsize=(11,9.0));fig.patch.set_facecolor('#121e30');extent=[(ox-dx/2)/1000,(ox+(w-.5)*dx)/1000,(oz-dx/2)/1000,(oz+(h-.5)*dx)/1000]
cmap=ListedColormap(['#a9c8b8','#b66b65','#26394f'])
path=[r[0]['route']['observer']]
for i,x in enumerate(r):
 q=x['route'];g=np.frombuffer((D/'grids'/f"{q['grid_hash']}.bin").read_bytes(),dtype=np.uint8).reshape(h,w)
 known[g!=2]=g[g!=2]
 path.append(x['player'])
 if i in indices:
  ax=axs[indices.index(i)];ax.imshow(known,origin='lower',extent=extent,cmap=cmap,vmin=0,vmax=2,interpolation='nearest',aspect='equal')
  px,pz=np.array(path).T/1000;ax.plot(px,pz,color='#f5d56c',linewidth=2);ax.scatter(px[-1],pz[-1],c='#4de9ff',s=44,zorder=5,edgecolor='black')
  target=np.array(q['target'])/1000;ax.scatter(*target,marker='*',s=120,c='#f5d56c',edgecolor='black',zorder=6)
  ax.set_title(f"tick {x['tick']}｜累積観測 {np.count_nonzero(known!=2):,}/{w*h:,} セル｜今回の未知 {q['unknown']:,}",fontproperties=font,color='white',fontsize=13)
  ax.tick_params(colors='#c4d5e9');ax.set_xlabel('x (m)',color='white');ax.set_ylabel('z (m)',color='white')
  for s in ax.spines.values():s.set_color('#58718d')
fig.suptitle('R12 未知の場所を見ながら自律移動（実native観測記録）',fontproperties=font,color='#e9f3ff',fontsize=18)
fig.text(.06,.018,'緑：観測した通行候補　赤：観測した障害　紺：未観測　黄：実経路・目的地　水色：リヴ',fontproperties=font,color='#b8c9dc',fontsize=11)
fig.text(.06,.002,'図は観測履歴の集約。実世界の真値やリヴ内部の保存地図とは別。',fontproperties=font,color='#b8c9dc',fontsize=10)
fig.tight_layout(rect=[0,.045,1,.96]);fig.savefig(P/'R12-unknown-route.png',dpi=130,facecolor=fig.get_facecolor())
