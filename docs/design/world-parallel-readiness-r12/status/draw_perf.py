from pathlib import Path
import json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
P=Path(__file__).resolve().parent
d=json.loads((P.parent/'root/CROSS-VERIFY.json').read_text())['profile']
keys=['perf-auto-fixed','perf-full-fixed','perf-auto-switch','perf-full-switch','perf-auto-continuous','perf-direct-continuous','perf-full-continuous']
labels=['固定・適応','固定・全面','切替・適応','切替・全面','連続移動・適応','連続移動・キャッシュ固定','連続移動・全面']
keys,labels=zip(*[(k,l) for k,l in zip(keys,labels) if k in d])
fig,axs=plt.subplots(1,2,figsize=(12,5.5),gridspec_kw={'width_ratios':[1,1.5]});fig.patch.set_facecolor('#121e30')
f=fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
for ax in axs:
 ax.set_facecolor('#182942');ax.tick_params(colors='#c4d5e9');ax.grid(axis='x',alpha=.18);ax.set_axisbelow(True)
 for s in ax.spines.values():s.set_color('#58718d')
for i,k in enumerate(keys):
 v=d[k];c='#6cd3ba' if 'auto' in k else '#7a92b2'
 axs[0].barh(i,v['cpu']['mean_ms'],color=c,height=.5)
 axs[0].text(v['cpu']['mean_ms']+.03,i,f"{v['cpu']['mean_ms']:.2f}",color='white',va='center',fontsize=10)
 axs[1].barh(i,v['wall']['p95_ms'],height=.5,color='#43739b');axs[1].scatter(v['wall']['median_ms'],i,c='#a4ebce',s=45,zorder=3)
 axs[1].text(v['wall']['p95_ms']+.12,i,f"{v['wall']['p95_ms']:.1f}",color='white',va='center',fontsize=10)
axs[0].set_yticks(range(len(keys)),labels,fontproperties=f,color='white');axs[1].set_yticks(range(len(keys)),['']*len(keys))
for ax in axs:ax.invert_yaxis()
axs[0].set_xlim(0,max(d[k]['cpu']['mean_ms'] for k in keys)*1.26)
axs[1].set_xlim(0,max(d[k]['wall']['p95_ms'] for k in keys)*1.20);axs[1].axvline(8.333,color='#f9a8d4',linestyle='--');axs[1].set_xlabel('wall time p95 (ms/tick)',color='white')
axs[0].set_xlabel('CPU mean (ms/tick)',color='white')
axs[0].set_title('CPU処理時間の平均',fontproperties=f,color='white');axs[1].set_title('実経過時間の95%点',fontproperties=f,color='white')
fig.suptitle('R12 実native統合処理｜適応描画と全面描画の比較',fontproperties=f,color='white',fontsize=16)
fig.text(.06,.027,'左：緑＝適応　右：緑点＝中央値、破線8.33ms＝120FPS相当の参考。並行CPU負荷あり、最大値は台帳で保持。',fontproperties=f,color='#c4d5e9',fontsize=11)
fig.text(.06,.002,'知覚・AI・物理・描画・保存用ログを含む限定シーン。製品最大FPSではない。',fontproperties=f,color='#c4d5e9',fontsize=11)
fig.tight_layout(rect=[0,.075,1,.94]);fig.savefig(P/'R12-native-performance.png',dpi=130,facecolor=fig.get_facecolor())
