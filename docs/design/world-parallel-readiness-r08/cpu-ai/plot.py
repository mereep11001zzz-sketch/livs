import json,pathlib
import numpy as np
from matplotlib import pyplot as plt,font_manager
HERE=pathlib.Path(__file__).resolve().parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
rows=json.load(open(HERE/'matched-comparison.json'))
weeks=np.arange(1,5)
def series(k,metric):
    v=np.array([[r[k][metric] for r in rows if r['week']==w] for w in weeks])
    return v.mean(1),v.min(1),v.max(1)
fig,axs=plt.subplots(2,1,figsize=(8,9),dpi=150,layout=None)
fig.suptitle('LIVS R08｜CPU自律AIの限定比較',fontsize=23,fontweight='bold')
for ax,metric,title in zip(axs,['leisure_mean_reward','mean_skill'],['① 余暇の実体験報酬（高いほど本人の好み）','② 幅広い技能の平均（選好学習の副作用も表示）']):
 for key,label,col in [('learn','体験から個性を学習','#0968C8'),('baseline','固定選好（技能更新は同じ）','#8493A5')]:
    m,l,h=series(key,metric);ax.plot(weeks,m,marker='o',lw=3,label=label,color=col);ax.fill_between(weeks,l,h,color=col,alpha=.15)
    ax.annotate(f'{m[-1]:.1f}',(4,m[-1]),xytext=(-5,8),textcoords='offset points',ha='right',weight='bold',color=col)
 ax.set_title(title,fontsize=15,loc='left');ax.set_xticks(weeks,labels=[f'{w}週' for w in weeks]);ax.set_ylim(0,105);ax.grid(axis='y',alpha=.2);ax.legend(loc='upper left',fontsize=10)
fig.subplots_adjust(left=.10,right=.96,bottom=.11,top=.90,hspace=.34)
fig.text(.03,.025,'各群512個体 × 5乱数種・28世界日。合成環境。実ゲーム・人間行動の妥当性・5億個体の成立は未認定。',fontsize=10)
fig.savefig(HERE/'CPU-AI-R08-comparison.png',bbox_inches='tight')
