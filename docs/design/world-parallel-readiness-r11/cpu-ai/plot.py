import json,pathlib
import numpy as np
from matplotlib import pyplot as plt,font_manager
from matplotlib.colors import ListedColormap
HERE=pathlib.Path(__file__).resolve().parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
a=json.load(open(HERE/'W142-NATIVE-PROVISIONAL.json'));m=a['meta'];gridpath=HERE.parent/'contract'/'evidence'/'A-provisional'/'grids'
grid=np.frombuffer((gridpath/(a['steps'][0]['grid_hash']+'.bin')).read_bytes(),dtype=np.uint8).reshape(m['depth'],m['width'])
pts=np.array([a['steps'][0]['before']]+[x['after'] for x in a['steps']])/1000
extent=[(m['origin_x']-25)/1000,(m['origin_x']+m['width']*50-25)/1000,(m['origin_z']-25)/1000,(m['origin_z']+m['depth']*50-25)/1000]
fig,axs=plt.subplots(2,1,figsize=(10,9),dpi=150,gridspec_kw={'height_ratios':[2,1]})
fig.suptitle('LIVS R11｜測量済み室内で自動経路を選ぶ',fontsize=22,fontweight='bold')
ax=axs[0];ax.imshow(grid,origin='lower',extent=extent,interpolation='nearest',cmap=ListedColormap(['#E5EEF2','#506070','#F7D38A']),vmin=0,vmax=2)
ax.plot(pts[:,0],pts[:,1],color='#00B676',lw=3,label='実行した移動経路')
ax.scatter(*pts[0],s=100,color='#186AE3',marker='o',label='開始')
ax.scatter(*pts[-1],s=140,color='#FFD227',edgecolor='#2E3440',marker='*',label='単一目標')
ax.set_title('初回の既知地図＋全210移動（途中の明示地点なし）',fontsize=14,loc='left')
ax.set_xlabel('室内 X (m)');ax.set_ylabel('室内 Z (m)');ax.legend(loc='upper left',fontsize=10);ax.set_aspect('equal')
ax=axs[1];v=[8,252];bars=ax.barh(['A* 再計画','経路キャッシュ再利用'],v,color=['#E9A635','#00996B'])
ax.bar_label(bars,labels=[f'{x}回' for x in v],padding=4,fontsize=12);ax.set_xlim(0,280);ax.set_title('260決定の経路キャッシュ（実W142）',fontsize=14,loc='left');ax.xaxis.grid(alpha=.2);ax.set_axisbelow(True)
fig.subplots_adjust(left=.20,right=.97,bottom=.14,top=.9,hspace=.32)
fig.text(.04,.055,'目標にtick213到着、物理移動阻止0回、到着後WAIT 50回。8地図版を独立照合。\n既知の測量済みfixture地図で、視界・未知地図の探索・全身移動の成立は未認定。',fontsize=11)
fig.savefig(HERE/'R11-AI-autonomous.png',bbox_inches='tight')
