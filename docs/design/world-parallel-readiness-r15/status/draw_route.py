from pathlib import Path
import json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
P=Path(__file__).resolve().parent
f=fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
d=P.parent/'contract/evidence/A-main'
tr=[json.loads(s) for s in (d/'trace.jsonl').read_text().splitlines()]
rows={r['tick']:r for r in tr}
r=[rows[t] for t in sorted(rows)]; t=[x['tick'] for x in r]
fig,axs=plt.subplots(3,1,figsize=(11,10),sharex=True,gridspec_kw={'height_ratios':[2.2,1.2,2]});fig.patch.set_facecolor('#121e30')
for a in axs:
 a.set_facecolor('#182942');a.grid(alpha=.15);a.tick_params(colors='#d2e3f0')
 for sp in a.spines.values():sp.set_color('#58718d')
def task(x):return next((a for a in x['tasks'] if a['id']==15003),None)
active=[max(0,x['schedule'][0]-15000) if x['schedule'][0] else 0 for x in r]
axs[0].step(t,active,where='post',color='#7dd3fc',lw=2,label='選択中の用事')
axs[0].set_yticks([0,1,2,3,4],['なし','通常1','通常2','重要な約束','別の高優先度'],fontproperties=f)
axs[0].axvspan(14,17,color='#fbbf24',alpha=.28,label='相談待ち')
axs[0].legend(prop=f,facecolor='#182942',labelcolor='white',loc='upper right')
axs[0].set_title('R15 実エンジン｜予定判断・到着・物理作用・結果確定',fontproperties=f,color='white',fontsize=17)
arr=[int(bool(task(x) and task(x)['navigation'][8])) for x in r]
perm=[int(bool(task(x) and task(x)['effect'][1])) for x in r]
done=[int(bool(task(x) and task(x)['effect'][3])) for x in r]
for v,k,col in [(arr,'到着','#7dd3fc'),(perm,'権限','#fbbf24'),(done,'確定','#a7f3d0')]:
 axs[1].step(t,v,where='post',label=k,color=col,lw=2)
axs[1].set_yticks([0,1]);axs[1].legend(prop=f,facecolor='#182942',labelcolor='white',ncol=3,loc='upper left')
z=[x['bodies'][3]['pose'][2] for x in r];z0=z[0]
axs[2].plot(t,[v-z0 for v in z],color='#7dd3fc',lw=2,label='物理代理が動かした家具')
axs[2].axhline(100,color='white',ls='--',alpha=.5,label='比較線100mm')
axs[2].set_ylabel('家具の変位（mm）',fontproperties=f,color='white');axs[2].legend(prop=f,facecolor='#182942',labelcolor='white',loc='upper left')
for a in axs:
 a.axvspan(63,70,color='#fca5a5',alpha=.16)
 a.axvspan(77,196,color='#7dd3fc',alpha=.08)
 a.axvline(197,color='#a7f3d0',ls=':',lw=1.5)
axs[2].set_xlabel('エンジンtick（物理60Hz）',fontproperties=f,color='white')
fig.text(.07,.016,'赤帯：権限なし。青帯：実有限力入力。緑点線：結果の1回確定。実人体の操作ではない。',fontproperties=f,color='#b7c8de',fontsize=11)
fig.tight_layout(rect=[0,.04,1,1]);fig.savefig(P/'R15-dynamic-route.png',dpi=140,facecolor=fig.get_facecolor())
