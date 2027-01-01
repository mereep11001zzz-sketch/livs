import json,pathlib
import numpy as np
from matplotlib import pyplot as plt,font_manager
HERE=pathlib.Path(__file__).resolve().parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
rows=json.load(open(HERE/'matched-comparison.json'));rows=[r for r in rows if r['week']==4]
policies=['fixed','preference','multi']; labels=['固定選好','R08 選好学習','R09 目標学習']
colors=['#8493A5','#0968C8','#14946D']
def means(fn):return [np.mean([fn(r[p]) for r in rows]) for p in policies]
fig,axs=plt.subplots(2,2,figsize=(10,8),dpi=150)
fig.suptitle('LIVS R09｜本人の目標でAIの学習を分ける',fontsize=22,fontweight='bold')
metrics=[('余暇の体験報酬（点）',lambda d:d['leisure_mean_reward']),
 ('全4技能の平均（点）',lambda d:d['mean_skill']),
 ('幅広い技能60の目標達成率（%）',lambda d:d['goals']['generalist']['target_slot_rate']*100),
 ('専門技能90の目標達成率（%）',lambda d:d['goals']['specialist']['target_slot_rate']*100)]
for ax,(title,fn) in zip(axs.flat,metrics):
    v=means(fn);bars=ax.bar(np.arange(3),v,color=colors,width=.57)
    ax.bar_label(bars,labels=[f'{a:.1f}' for a in v],padding=4,fontsize=12)
    ax.set_title(title,fontsize=13,loc='left');ax.set_ylim(0,110);ax.set_xticks(np.arange(3),labels=labels,fontsize=9);ax.grid(axis='y',alpha=.17);ax.set_axisbelow(True)
fig.subplots_adjust(left=.09,right=.96,bottom=.12,top=.88,wspace=.30,hspace=.30)
fig.text(.04,.035,'512個体 × 3群 × 5乱数種・28世界日。楽しみ優先の個体はR08と同一。\n全体平均技能は固定選好に未達。合成試作・正式採用なし。',fontsize=10)
fig.savefig(HERE/'R09-AI-comparison.png',bbox_inches='tight')
