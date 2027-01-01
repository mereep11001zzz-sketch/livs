from pathlib import Path
import csv,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
P=Path(__file__).resolve().parent
font=fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
rows=list(csv.DictReader((P.parent/'cpu-physics/results/pose.csv').open()))
fig,ax=plt.subplots(figsize=(10.2,5.0));fig.patch.set_facecolor('#121e30');ax.set_facecolor('#182942')
for mode,body,label,style,color in [(0,0,'身体代理：接触する', '-', '#7dd3fc'),(0,1,'箱：速度を受ける', '-', '#fbbf24'),(1,0,'身体代理：接触なし（対照）','--','#95a8be'),(1,1,'箱：接触なし（対照）',':','#95a8be')]:
 q=[r for r in rows if r['phase']=='continuous' and int(r['mode'])==mode and int(r['body'])==body and int(r['tick'])<=15]
 ax.plot([int(r['tick']) for r in q],[float(r['vx_mm_s']) for r in q],style,marker='o' if mode==0 else None,label=label,color=color,linewidth=2)
ax.axvline(3,color='#f9a8d4',alpha=.8,linestyle='--');ax.annotate('接触後の速度伝達',xy=(3,278),xytext=(5,500),color='#f9a8d4',fontproperties=font,arrowprops=dict(arrowstyle='->',color='#f9a8d4'))
ax.set_ylabel('水平速度 (mm/s)',fontproperties=font,color='white');ax.set_xlabel('native tick (60 Hz)',fontproperties=font,color='white')
ax.set_title('R11 実Jolt：身体代理と箱の双方向接触',fontproperties=font,color='white',fontsize=15)
ax.grid(alpha=.18);ax.tick_params(colors='#c4d5e9')
for spine in ax.spines.values():spine.set_color('#58718d')
ax.legend(prop=font,facecolor='#182942',labelcolor='white',edgecolor='#58718d',loc='upper right')
fig.text(.05,.01,'床・質量・摩擦を固定。対照は箱の距離だけ変更。直立60kg代理で実人体とは別。',fontproperties=font,color='#b7c8de',fontsize=11)
fig.tight_layout(rect=[0,.04,1,1]);fig.savefig(P/'R11-physical-contact.png',dpi=140,facecolor=fig.get_facecolor());plt.close(fig)
