import json,pathlib
import numpy as np
from matplotlib import pyplot as plt,font_manager
HERE=pathlib.Path(__file__).resolve().parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
data=json.load(open(HERE/'TEMPORAL-CONTROLS.json'))
fig,axs=plt.subplots(2,1,figsize=(10,8.3),dpi=150)
fig.suptitle('LIVS R13｜見えた根拠から、止まった経路を再開',fontsize=22,fontweight='bold')
ax=axs[0];r=data['same_class_reopen']['rows']
ax.step([x['tick'] for x in r],[x['position'][0]*50 for x in r],where='post',lw=3,color='#00996B',label='R13 実結果で進む位置')
ax.plot([0,3],[0,0],ls='--',lw=2,color='#8292A6',label='凍結R12 負例（比較範囲）')
for x in r:
 t=x['tick'];label=['阻止','未観測→WAIT','clear 1回→WAIT','clear 2回→試行','到達'][t]
 ax.annotate(label,(t,x['position'][0]*50),textcoords='offset points',xytext=(0,12 if t else 15),ha='center',fontsize=9)
ax.set_ylim(-10,140);ax.set_xticks(range(5));ax.set_ylabel('位置 (mm)');ax.set_xlabel('権威時刻 tick');ax.set_title('同じclear分類の再観測：R12の停止を解消',fontsize=14,loc='left');ax.legend(loc='upper left',fontsize=9);ax.grid(alpha=.2)
ax=axs[1];r=data['stationary']['rows'];attempt=[x['tick'] for x in r if x['direction']!=[0,0]]
# True stationary obstacle never moved, every proposed movement remained rejected.
ax.scatter(attempt,[1]*len(attempt),color='#C75B4A',s=65,label='変位を試行した時刻（全阻止）')
for t in attempt:ax.text(t,1.12,str(t),ha='center',fontsize=10)
ax.hlines(0,0,130,color='#00996B',lw=2,label='実変位 0（不正通過なし）')
ax.set_xlim(-5,133);ax.set_ylim(-.2,1.5);ax.set_yticks([0,1],labels=['実移動','提案']);ax.set_xlabel('権威時刻 tick');ax.set_title('固定障害では連続的に試行せず、冷却2→4→8→16→32→64',fontsize=14,loc='left');ax.grid(axis='x',alpha=.2);ax.legend(loc='upper right',fontsize=9)
fig.subplots_adjust(left=.12,right=.96,bottom=.13,top=.88,hspace=.40)
fig.text(.04,.035,'合成3×1格子の再現試験。両端の生観測clearが2連続必要、未観測・遮蔽なら再試行不可。\n実世界の隠れた真値は入力しない。変位の権威判定はAI外部。正式採用なし。',fontsize=10)
fig.savefig(HERE/'R13-temporal-controls.png',bbox_inches='tight')
