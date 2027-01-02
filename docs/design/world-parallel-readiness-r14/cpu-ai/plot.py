import json,pathlib
import numpy as np
from matplotlib import pyplot as plt,font_manager
HERE=pathlib.Path(__file__).resolve().parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
r=json.load(open(HERE/'TASK-CONTROLS.json'))
fig,axs=plt.subplots(2,1,figsize=(10,8.4),dpi=150)
fig.suptitle('LIVS R14｜未完の用事を保留し、別行動を許可',fontsize=22,fontweight='bold')
for k,label,col in [('blocked','阻止のまま','#8292A6'),('hidden_cleared','隠れた解除（同じ観測）','#D59E43'),('direct_clear','現在clearを直接観測','#00996B')]:
 rows=r[k]['rows'];x=[a['tick'] for a in rows];v=[a['task_after'][1] for a in rows]
 axs[0].step(x,v,where='post',color=col,lw=3 if k=='direct_clear' else 2,ls='--' if k=='hidden_cleared' else '-',label=label)
axs[0].set_yticks([1,2,3,4,5],labels=['本来の用事','保留（未完）','代替経路','本来の完了','期限切れ'])
axs[0].set_ylim(.7,5.2);axs[0].set_xticks(range(10));axs[0].set_xlabel('権威 tick');axs[0].set_title('同じtask IDの状態。隠れた真値だけでは再開しない',fontsize=14,loc='left');axs[0].grid(alpha=.2);axs[0].legend(loc='upper left',fontsize=9)
ax=axs[1]
for k,label,col in [('exploration_budget','主目的 frontier 予算3','#00996B'),('fallback_budget','代替 frontier 独立予算2','#0968C8')]:
 q=r[k];pos=np.array([a['after'][0] for a in q]);ticks=[a['tick'] for a in q]
 ax.step(ticks,pos,where='post',lw=3,label=label,color=col)
ax.set_title('移動予算を使い切ったら、100%到達と誤認せず停止',fontsize=14,loc='left');ax.set_xlabel('権威 tick');ax.set_ylabel('実変位位置 (mm)');ax.grid(alpha=.2);ax.legend(fontsize=10)
fig.subplots_adjust(left=.19,right=.96,bottom=.13,top=.88,hspace=.42)
fig.text(.04,.035,'保留＝放棄・到着ではない。代替地点到着も本来の完了ではない。次の観測・許可・期限を別管理。\n合成C ABI試験の結果。実生活全体・正式採用は未成立。',fontsize=10)
fig.savefig(HERE/'R14-task-controls.png',bbox_inches='tight')
