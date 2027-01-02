import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
P=Path(__file__).resolve().parent;d=json.loads((P.parent/'supply/TRACK-SUMMARY.json').read_text())
f=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
fig,ax=plt.subplots(1,2,figsize=(10,4.4),dpi=150)
values=[d['matched_gate_passes'],d['matched_fallbacks']]
ax[0].bar([0,1],values,color=['#4f997f','#c78b38'])
ax[0].set_xticks([0,1],['限定条件合格','詳細セルへ戻す'],fontproperties=f);ax[0].set_ylabel('対照条件数',fontproperties=f)
for i,v in enumerate(values):ax[0].text(i,v+2,str(v),ha='center',fontsize=14)
ax[0].set_ylim(0,110);ax[0].set_title('細分割への戻しが必要な95条件',fontproperties=f)
x=list(d['adaptive_worst_L1_by_tol']);y=[100*v for v in d['adaptive_worst_L1_by_tol'].values()]
ax[1].plot(range(3),y,marker='o',lw=3,c='#267cad');ax[1].set_xticks(range(3),x)
ax[1].set_ylabel('最悪L1誤差 (%)',fontproperties=f);ax[1].set_xlabel('局所誤差許容値',fontproperties=f);ax[1].set_title('有限水量の適応計算で誤差低下',fontproperties=f);ax[1].grid(alpha=.25)
fig.suptitle('LIVS R20｜水・供給の縮約精度と対照結果',fontproperties=f,fontsize=16)
fig.text(.5,.015,'合成地形による限定検証。実流域、60水源の認定、製品供給は未成立。',fontproperties=f,ha='center')
fig.tight_layout(rect=[0,.06,1,.91]);fig.savefig(P/'R20-supply-review.png')
