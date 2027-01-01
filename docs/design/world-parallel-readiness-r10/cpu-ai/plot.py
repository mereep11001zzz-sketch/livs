import pathlib,json
import numpy as np
from matplotlib import pyplot as plt,font_manager
HERE=pathlib.Path(__file__).resolve().parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
base=HERE.parent/'contract'/'evidence'
fig,axs=plt.subplots(1,2,figsize=(10.5,5.4),dpi=140)
fig.suptitle('LIVS R10｜実W142でCPU AIを連続学習',fontsize=21,fontweight='bold')
for name,label,col in [('A-fixed','固定方策','#94A3B8'),('A-alt78','結果から学習','#12956A')]:
 rows=[json.loads(x) for x in (base/name/'trace.jsonl').read_text().splitlines()]
 points=np.array([r['player'] for r in rows])/1000
 axs[0].plot(points[:,0],points[:,1],label=label,color=col,lw=2)
 if name=='A-alt78':
  p=np.array([r['player'] for r in rows if r.get('ai') and not r['ai']['committed']])/1000
  axs[0].scatter(p[:,0],p[:,1],s=10,color='#C55B47',label='学習群の阻止位置')
axs[0].scatter([8.8],[.7],marker='*',s=120,color='#D4AC0D',label='明示した最終地点')
axs[0].set_title('実行した位置の履歴',fontsize=13,loc='left');axs[0].set_xlabel('室内X (m)');axs[0].set_ylabel('室内Z (m)');axs[0].axis('equal');axs[0].grid(alpha=.2);axs[0].legend(fontsize=8,loc='upper left')
x=np.arange(2);w=.26
for j,(name,val,col) in enumerate([('実移動',[248,260],'#12956A'),('WAIT',[19,18],'#94A3B8'),('変位阻止',[33,22],'#C55B47')]):
 bars=axs[1].bar(x+(j-1)*w,val,w,label=name,color=col);axs[1].bar_label(bars,padding=3,fontsize=10)
axs[1].set_xticks(x,labels=['固定方策','結果学習']);axs[1].set_ylim(0,300);axs[1].set_title('300回の同条件決定結果',fontsize=13,loc='left');axs[1].legend(fontsize=10,loc='upper right');axs[1].grid(axis='y',alpha=.2);axs[1].set_axisbelow(True)
fig.subplots_adjust(left=.09,right=.97,bottom=.20,top=.84,wspace=.28)
fig.text(.04,.045,'阻止33→22（33.3%減）。両群とも明示waypoint終点へ到達。初回自力目的地は未到達。\n限定CPU候補の実物理試験。自動経路探索・全身・全世界・製品認定は未成立。',fontsize=10)
fig.savefig(HERE/'R10-AI-native.png',bbox_inches='tight')
