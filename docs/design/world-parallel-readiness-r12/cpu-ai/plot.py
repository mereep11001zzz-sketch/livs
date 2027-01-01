import json,pathlib
import numpy as np
from matplotlib import pyplot as plt,font_manager
from matplotlib.colors import ListedColormap
HERE=pathlib.Path(__file__).resolve().parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
a=json.load(open(HERE/'W142-NATIVE-REPLAY.json'));m=a['meta'];gd=HERE.parent/'contract'/'evidence'/'A-alt78'/'grids'
mem=np.full(m['width']*m['depth'],2,dtype=np.uint8)
for e in a['steps']:
 g=np.frombuffer((gd/(e['grid_hash']+'.bin')).read_bytes(),dtype=np.uint8);k=g!=2;mem[k]=g[k]
grid=mem.reshape(m['depth'],m['width'])
pts=np.array([a['steps'][0]['before']]+[x['after'] for x in a['steps']])/1000
extent=[(m['origin_x']-25)/1000,(m['origin_x']+m['width']*50-25)/1000,(m['origin_z']-25)/1000,(m['origin_z']+m['depth']*50-25)/1000]
fig,axs=plt.subplots(2,1,figsize=(10.5,9),dpi=150,gridspec_kw={'height_ratios':[2,1]})
fig.suptitle('LIVS R12｜見えた範囲から未知の経路を探索',fontsize=21,fontweight='bold')
ax=axs[0];ax.imshow(grid,origin='lower',extent=extent,interpolation='nearest',cmap=ListedColormap(['#E5EEF2','#43556C','#CBD0D7']),vmin=0,vmax=2)
ax.plot(pts[:,0],pts[:,1],color='#00B676',lw=3,label='実行した経路')
ax.scatter(*pts[0],s=100,color='#186AE3',label='開始')
ax.scatter(*pts[-1],s=140,color='#FFD227',edgecolor='#2E3440',marker='*',label='目標')
from matplotlib.patches import Patch
handles,labels=ax.get_legend_handles_labels();handles.extend([Patch(color='#E5EEF2',label='観測済通行可能'),Patch(color='#43556C',label='観測済阻止'),Patch(color='#CBD0D7',label='未観測')])
ax.legend(handles=handles,loc='upper left',fontsize=9,ncol=2)
ax.set_title('全地図を渡さず、観測の累積だけで目標に到達',fontsize=14,loc='left');ax.set_xlabel('室内 X (m)');ax.set_ylabel('室内 Z (m)');ax.set_aspect('equal')
ax=axs[1];tick=[e['tick'] for e in a['steps']];known=np.array([e['known_memory'] for e in a['steps']]);vis=np.array([e['raw_visible'] for e in a['steps']]);allcells=m['width']*m['depth']
ax.plot(tick,known/allcells*100,lw=3,color='#00996B',label='累積観測済セル')
ax.plot(tick,vis/allcells*100,lw=2,color='#186AE3',label='その瞬間の視界')
ax.axvline(a['arrival_tick'],ls='--',color='#E9A635',label='目標到着')
ax.set_ylim(0,100);ax.set_xlabel('共通実行 tick');ax.set_ylabel('全格子に対する割合 (%)');ax.set_title('既知セル35.3%・未観測64.7%を保持',fontsize=14,loc='left');ax.legend(loc='upper left',fontsize=9);ax.grid(alpha=.18)
fig.subplots_adjust(left=.11,right=.96,bottom=.14,top=.9,hspace=.3)
fig.text(.04,.04,'半径1.2m・前方180°・物体の遮蔽。独立幾何9,996,000セルの不一致0。210移動、阻止0。\n限定的な既存物理fixtureの人工視界で、全身・人間の視覚・全世界認定は未成立。',fontsize=10)
fig.savefig(HERE/'R12-AI-visibility.png',bbox_inches='tight')
