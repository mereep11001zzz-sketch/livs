from pathlib import Path
import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.colors import ListedColormap
P=Path(__file__).resolve().parent;D=P.parent/'contract/evidence/A-alt78'
font=fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
m=json.loads((D/'grids/meta.json').read_text());w,h,ox,oz,s=m['width'],m['depth'],m['origin_x'],m['origin_z'],m['resolution_mm']
trace=[json.loads(x) for x in (D/'trace.jsonl').read_text().splitlines()];r=[x for x in trace if x.get('route')]
pa=next(x['tick'] for x in r if x['task'][1]==3);fa=next(x['tick'] for x in r if x['task'][7]);arr=next(x['tick'] for x in r if x['task'][1]==4)
indices=[max(0,next(i for i,x in enumerate(r) if x['tick']==pa)-1),next(i for i,x in enumerate(r) if x['tick']==fa),next(i for i,x in enumerate(r) if x['tick']==arr)]
labels=['① 追い続けない：探索予算に達し、別の目的地を選ぶ','② 別の用事の場所に到着：元の目標は未完了のまま','③ 直接再観測して再開：同じ目標・同じリヴで到着']
fig,axs=plt.subplots(3,1,figsize=(11,9.6));fig.patch.set_facecolor('#121e30');cmap=ListedColormap(['#a9c8b8','#b66b65','#26394f']);known=np.full((h,w),2,np.uint8);path=[r[0]['route']['observer']]
extent=[(ox-s/2)/1000,(ox+(w-.5)*s)/1000,(oz-s/2)/1000,(oz+(h-.5)*s)/1000]
for i,x in enumerate(r):
 q=x['route'];g=np.frombuffer((D/'grids'/f"{q['grid_hash']}.bin").read_bytes(),dtype=np.uint8).reshape(h,w);known[g!=2]=g[g!=2];path.append(x['player'])
 if i not in indices:continue
 ax=axs[indices.index(i)]
 ax.imshow(known,origin='lower',extent=extent,cmap=cmap,vmin=0,vmax=2,interpolation='nearest',aspect='equal');px,pz=np.array(path).T/1000;ax.plot(px,pz,color='#f3d15f',lw=2);ax.scatter(px[-1],pz[-1],c='#4de9ff',s=60,zorder=5,edgecolor='black')
 goal=np.array(q['primary_target'])/1000;ax.scatter(*goal,marker='*',s=170,c='#f3d15f',edgecolor='black',zorder=6)
 ax.scatter(6.1,1.8,marker='D',s=75,c='#d8b4fe',edgecolor='black',zorder=7)
 for b,col,shape in [(2,'#83d5ee','o'),(3,'#ffae79','s')]:
  a=x['bodies'][b]['pose'];ax.scatter(a[0]/1000,a[2]/1000,marker=shape,c=col,s=85,edgecolor='#111827',zorder=7)
 ax.set_title(f"{labels[indices.index(i)]}｜tick {x['tick']}",fontproperties=font,color='white',fontsize=14)
 ax.tick_params(colors='#c4d5e9');ax.set_xlabel('x (m)',color='white');ax.set_ylabel('z (m)',color='white')
 for sp in ax.spines.values():sp.set_color('#58718d')
fig.suptitle('R14 実native：同一リヴの目標中断・代替移動・再開',fontproperties=font,color='#e9f3ff',fontsize=18)
fig.text(.05,.016,'緑：観測済み通行候補　赤：観測障害　紺：未観測　黄：実経路・元の目標　紫：代替目的地　橙：家具',fontproperties=font,color='#b8c9dc',fontsize=10)
fig.text(.05,.001,'背景は実観測履歴。物理位置を示すマーカーは説明用であり、AIの隠れた真値入力ではない。',fontproperties=font,color='#b8c9dc',fontsize=10)
fig.tight_layout(rect=[0,.046,1,.95]);fig.savefig(P/'R14-dynamic-route.png',dpi=130,facecolor=fig.get_facecolor())
