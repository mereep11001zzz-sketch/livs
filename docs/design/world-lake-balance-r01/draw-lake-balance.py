from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image
P=Path(__file__).resolve().parent
a=json.load(open(P/'lake-balance-review.json'));b=json.load(open(P/'shallow-balance-review.json'));v=json.load(open(P/'validation.json'))
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
fig=plt.figure(figsize=(12,10),facecolor='#f6f3ec')
fig.text(.05,.96,'LIVS  |  湖・湿地の季節水収支比較',fontsize=24,weight='bold',color='#183f4a')
fig.text(.05,.918,'同じ流域・地形で水の出入りと水位を比較  /  蒸発・地下への損失は仮の3条件',fontsize=12,color='#526d73')
fig.text(.05,.87,'大・中規模 13候補 ｜ 浅い窪地 6候補 ｜ 既存水域20は水位未算定',fontsize=16,weight='bold',color='#35616b')
x=np.arange(4)
names=['G04-L01','G04-L02'];ref=next(q for q in a['runs'] if q['scenario']=='reference' and q['initial']=='dry')
ax=fig.add_axes([.08,.57,.84,.235])
for i,k in enumerate(names):
    q=ref['results'][k];vals=[s['overflow'] for s in q['seasonal']]
    ax.bar(x+(i-.5)*.32,vals,width=.30,color=['#347e9e','#73aaaa'][i],label=f'{k}  年間{sum(vals):.2f}km³')
ax.set_title('地溝帯の2湖盆：基準条件の季節別越流量（比較試算）',loc='left',fontsize=14,weight='bold',color='#183f4a')
ax.set_ylabel('km³ / 比較季節');ax.set_xticks(x,['春','夏','秋','冬']);ax.legend(frameon=False,fontsize=11);ax.grid(axis='y',alpha=.2);ax.spines[['top','right']].set_visible(False)
fig.text(.08,.515,'両湖盆は6条件すべてで水が持続し、越流も発生。実際の恒常湖の正式採用ではない。',fontsize=11,color='#526d73')
# In shallow cases use ranges of substep minima to show seasons rather than only end-of-season values.
# Volume fraction of each capacity: no false inference of lake depth from area.
for i,k in enumerate(['SHALLOW-05','SHALLOW-06']):
    c=next(c for c in b['comparison'] if c['id']==k)
    ax=fig.add_axes([.075+i*.48,.16,.40,.27])
    for sc,color,label in [('lower_loss','#5c9c87','低損失'),('reference','#347e9e','基準'),('higher_loss','#bf8050','高損失')]:
        run=next(q for q in b['runs'] if q['scenario']==sc and q['initial']=='dry');q=run['results'][k]
        vals=[g['min_volume']/c['capacity_km3']*100 for g in q['seasonal']]
        ax.plot(x,vals,marker='o',lw=2,color=color,label=f"{label} 最低深{q['min_depth_m']:.2f}m")
    ax.set_title(k+'  季節水面候補',loc='left',fontsize=14,weight='bold',color='#183f4a')
    ax.set_ylim(-3,103);ax.set_xticks(x,['春','夏','秋','冬']);ax.set_ylabel('各季節の最小貯水量（容量%）');ax.legend(frameon=False,fontsize=10,loc='best');ax.grid(alpha=.2);ax.spines[['top','right']].set_visible(False)
fig.text(.05,.102,'SHALLOW-06は高損失で一時的に乾く。浅水域・季節冠水域の成立条件は湿地の生態設計に渡す。',fontsize=12,weight='bold',color='#35616b')
fig.text(.05,.058,'大・中規模の8候補は全条件で周期変化が比較基準内、残る5候補は水位の確定を保留。',fontsize=11,color='#526d73')
fig.text(.05,.022,'季節は北半球基準。mm・km³は比較期間、実時間の長さに換算しない。氷床・水質・地下水は未確定。',fontsize=10,color='#526d73')
p=P/'LIVS-WORLD-LAKE-BALANCE-01.png';fig.savefig(p,dpi=125,facecolor=fig.get_facecolor());plt.close(fig);Image.open(p).convert('RGB').quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(p,optimize=True)
