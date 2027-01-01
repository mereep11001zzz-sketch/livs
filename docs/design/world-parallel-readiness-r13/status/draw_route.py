from pathlib import Path
import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.colors import ListedColormap
P=Path(__file__).resolve().parent;D=P.parent/'contract/evidence'
font=fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
fig,axs=plt.subplots(3,1,figsize=(11,9.6));fig.patch.set_facecolor('#121e30')
cmap=ListedColormap(['#a9c8b8','#b66b65','#26394f'])
for ax,name,label in zip(axs,['initial-260-no-scan','A-stationary','A-alt78'],['初回：260 tick・自主視線探索なし（未到達）','対照：120 tickで家具が目標を塞ぐ','改善：270 tick＋自律視線変更（到着）']):
 d=D/name;m=json.loads((d/'grids/meta.json').read_text());w,h,ox,oz,dx=m['width'],m['depth'],m['origin_x'],m['origin_z'],m['resolution_mm']
 rows=[json.loads(x) for x in (d/'trace.jsonl').read_text().splitlines() if x.strip()];rows=[x for x in rows if x.get('route')]
 if not rows:continue
 end=next((i for i,r in enumerate(rows) if r['arrival_tick']==r['tick']),len(rows)-1) if name=='A-alt78' else len(rows)-1
 rows=rows[:end+1];g=np.full((h,w),2,np.uint8);path=[rows[0]['route']['observer']]
 for x in rows:
  a=x['route'];s=np.frombuffer((d/'grids'/f"{a['grid_hash']}.bin").read_bytes(),dtype=np.uint8).reshape(h,w);g[s!=2]=s[s!=2];path.append(x['player'])
 extent=[(ox-dx/2)/1000,(ox+(w-.5)*dx)/1000,(oz-dx/2)/1000,(oz+(h-.5)*dx)/1000]
 ax.imshow(g,origin='lower',extent=extent,cmap=cmap,vmin=0,vmax=2,interpolation='nearest',aspect='equal')
 px,pz=np.array(path).T/1000;ax.plot(px,pz,color='#f3d15f',linewidth=1.9);ax.scatter(px[-1],pz[-1],c='#4de9ff',s=45,edgecolor='black',zorder=5)
 t=np.array(rows[-1]['route']['target'])/1000;ax.scatter(*t,marker='*',s=140,c='#f3d15f',edgecolor='black',zorder=6)
 for i,color,shape in [(2,'#8dd5f3','o'),(3,'#ffae79','s')]:
  b=rows[-1]['bodies'][i]['pose'];ax.scatter(b[0]/1000,b[2]/1000,marker=shape,c=color,s=90,edgecolor='#111827',zorder=7)
 ax.set_title(f"{label}｜tick {rows[-1]['tick']}・移動{rows[-1]['moved']}回",fontproperties=font,color='white',fontsize=14)
 ax.tick_params(colors='#c4d5e9');ax.set_xlabel('x (m)',color='white');ax.set_ylabel('z (m)',color='white')
 for s in ax.spines.values():s.set_color('#58718d')
fig.suptitle('R13 動く障害物と再観測：実nativeの経路比較',fontproperties=font,color='#e9f3ff',fontsize=18)
fig.text(.05,.016,'緑：観測済み通行候補　赤：観測済み障害　紺：未観測　黄：実移動／目標　青：リヴ・身体代理　橙：家具',fontproperties=font,color='#b8c9dc',fontsize=10)
fig.text(.05,.001,'背景は観測履歴を集約。障害の真値は図解用マーカーのみ、AIの入力ではない。',fontproperties=font,color='#b8c9dc',fontsize=10)
fig.tight_layout(rect=[0,.046,1,.95]);fig.savefig(P/'R13-dynamic-route.png',dpi=130,facecolor=fig.get_facecolor())
