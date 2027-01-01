from pathlib import Path
import json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
P=Path(__file__).resolve().parent
d=json.loads((P.parent/'root/CROSS-VERIFY.json').read_text())['profile']
keys=['perf-one','perf-two','perf-low','perf-switch','perf-continuous','perf-full']
labels=['候補 固定1枚','候補 固定2枚','候補 低詳細','候補 視点切替','候補 毎tick移動','旧全面描画']
y=list(range(len(keys)));fig,ax=plt.subplots(figsize=(10.4,5.7));fig.patch.set_facecolor('#121e30');ax.set_facecolor('#182942')
f=fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
for i,k in enumerate(keys):
 r=d[k]['wall'];ax.barh(i,r['p95_ms'],color='#43739b',height=.5);ax.scatter(r['median_ms'],i,c='#a4ebce',s=65,zorder=3);ax.scatter(r['max_ms'],i,marker='x',c='#ffba85',s=60,zorder=3)
 ax.text(r['p95_ms']+.22,i,f"{r['p95_ms']:.2f} ms",color='#e8effb',va='center',fontsize=10)
ax.axvline(8.333,color='#f9a8d4',linestyle='--',alpha=.8);ax.text(8.54,5.45,'120FPS相当の参考8.33ms',color='#f9a8d4',fontproperties=f,fontsize=10)
ax.set_yticks(y,labels,fontproperties=f,color='white');ax.invert_yaxis();ax.set_xlim(0,max(d[k]['wall']['max_ms'] for k in keys)*1.08);ax.tick_params(colors='#c4d5e9')
ax.set_xlabel('CPU統合ループの wall time / tick (ms)',fontproperties=f,color='white');ax.set_title('R11 実native：273 tick・同一行動条件の処理時間',fontproperties=f,color='white',fontsize=15)
ax.grid(axis='x',alpha=.18);ax.set_axisbelow(True)
for spine in ax.spines.values():spine.set_color('#58718d')
fig.text(.05,.035,'緑：中央値　青：95%点　橙×：最大値（初期化・負荷を含む）',fontproperties=f,color='#c4d5e9',fontsize=11)
fig.text(.05,.009,'限定空間・球/箱・640×400・Cloud CPU。製品120FPSの測定ではない。',fontproperties=f,color='#c4d5e9',fontsize=11)
fig.tight_layout(rect=[0,.075,1,1]);fig.savefig(P/'R11-native-performance.png',dpi=140,facecolor=fig.get_facecolor());plt.close(fig)
