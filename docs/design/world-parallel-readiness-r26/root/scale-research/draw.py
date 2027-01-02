import json, matplotlib
matplotlib.use('Agg')
from pathlib import Path
from matplotlib import pyplot as plt,font_manager
P=Path(__file__).resolve().parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
r=json.loads((P/'BENCHMARK-SUMMARY.json').read_text())['summary'];r=[x for x in r if x['population']==5000000]
fig,ax=plt.subplots(figsize=(9,5.8),layout='constrained');x=range(4)
ax.semilogy(x,[q['full_scan_ms_median']for q in r],'-o',label='全IDを走査',color='#ea7764',lw=3)
ax.semilogy(x,[q['active_index_ms_median']for q in r],'-o',label='既知の活動範囲だけ更新',color='#208aab',lw=3)
for i,q in enumerate(r):ax.annotate(f"{q['median_speed_ratio']:.1f}倍",(i,q['active_index_ms_median']),xytext=(5,-20 if i<3 else -26),textcoords='offset points',fontsize=11)
ax.set_xticks(list(x),['0.1%','1%','10%','100%']);ax.set_xlabel('活動状態の割合');ax.set_ylabel('30ステップの実測壁時計（ms・対数）');ax.grid(True,alpha=.25);ax.legend(loc='upper left')
fig.suptitle('LIVS 研究01｜500万状態・全状態一致の限定比較',fontsize=17)
ax.set_title('36試行すべて状態一致。実ゲーム・フレームレート・全世界の測定ではない。',fontsize=10)
fig.savefig(P/'scale-benchmark.png',dpi=140)
