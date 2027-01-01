from pathlib import Path
import json,matplotlib,numpy as np
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
P=Path(__file__).resolve().parent
font=fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
p=json.loads((P.parent/'root/CROSS-VERIFY.json').read_text())['profile']
groups=[('固定視点','perf-auto-fixed','perf-full-fixed'),('時々切替','perf-auto-switch','perf-full-switch'),('連続視点','perf-auto-continuous','perf-direct-continuous')]
fig,axs=plt.subplots(1,2,figsize=(11.8,5.4));fig.patch.set_facecolor('#121e30')
for a,k,title in zip(axs,['render_cpu','cpu'],['描画CPUの平均時間','全処理CPUの平均時間']):
 a.set_facecolor('#182942');a.grid(axis='y',alpha=.15);a.tick_params(colors='#d2e3f0');a.set_axisbelow(True)
 for sp in a.spines.values():sp.set_color('#58718d')
 vals=[[p[x][k]['mean_ms'] for _,x,y in groups],[p[y][k]['mean_ms'] for _,x,y in groups]]
 for i,(v,c,l) in enumerate(zip(vals,['#7dd3fc','#9ca9c1'],['R13 自動選択','同一条件の対照'])):
  bars=a.bar(np.arange(3)+(.19 if i else -.19),v,.36,color=c,label=l)
  a.bar_label(bars,fmt='%.2f',color='#ecf4ff',fontsize=10,padding=3)
 a.set_ylim(0,max(max(v) for v in vals)*1.28);a.set_xticks(np.arange(3),[x[0] for x in groups],fontproperties=font);a.set_ylabel('ms/tick',color='white');a.set_title(title,fontproperties=font,color='white',fontsize=15)
 a.legend(prop=font,facecolor='#182942',labelcolor='white',edgecolor='#58718d',loc='upper left')
fig.suptitle('R13 同一シーン・同一操作でのCPU描画比較',fontproperties=font,color='white',fontsize=18)
fig.text(.04,.018,'固定・切替の対照は正準全描画、連続は直接全描画。全て514 tickの限定場。製品120FPSの認定ではない。',fontproperties=font,color='#c4d5e9',fontsize=11)
fig.tight_layout(rect=[0,.06,1,.92]);fig.savefig(P/'R13-native-performance.png',dpi=135,facecolor=fig.get_facecolor())
