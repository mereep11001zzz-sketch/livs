from pathlib import Path
import json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
P=Path(__file__).resolve().parent;f=fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
d=P.parent/'contract/evidence/A-main';tr=[json.loads(s) for s in (d/'trace.jsonl').read_text().splitlines()]
r=list({x['tick']:x for x in tr}.values());t=[x['tick']/60 for x in r]
fig,axs=plt.subplots(3,1,figsize=(11,10),sharex=True,gridspec_kw={'height_ratios':[2,1.3,1.7]});fig.patch.set_facecolor('#121e30')
for a in axs:
 a.set_facecolor('#182942');a.grid(alpha=.15);a.tick_params(colors='#d2e3f0')
 for sp in a.spines.values():sp.set_color('#58718d')
axs[0].plot(t,[x['bodies'][2]['pose'][0] for x in r],color='#7dd3fc',lw=2,label='同一リヴ身体 X')
axs[0].plot(t,[x['bodies'][2]['pose'][2] for x in r],color='#a7f3d0',lw=2,label='同一リヴ身体 Z')
axs[0].plot(t,[x['bodies'][3]['pose'][2] for x in r],color='#fbbf24',lw=2,label='家具 Z')
axs[0].set_ylabel('実位置 [mm]',fontproperties=f,color='white');axs[0].legend(prop=f,facecolor='#182942',labelcolor='white',ncol=3)
axs[0].set_title('R16 実エンジン｜同一の簡易身体・予約・物理作用・時刻',fontproperties=f,color='white',fontsize=17)
for key,col,label in [(lambda x:x['task'][1]==4,'#7dd3fc','経路到着'),(lambda x:x['effect'][1],'#fbbf24','最新権限'),(lambda x:x['window'][4],'#c084fc','予約'),(lambda x:x['effect'][3],'#a7f3d0','結果確定')]:
 axs[1].step(t,[int(key(x)) for x in r],where='post',color=col,label=label,lw=2)
axs[1].legend(prop=f,facecolor='#182942',labelcolor='white',ncol=4,loc='upper left');axs[1].set_yticks([0,1])
world=[(x['clock'][2]-86400*185)/185 for x in r]
axs[2].plot(t,world,color='#a7f3d0',lw=2.8,label='共通世界時刻（翌日0時からの秒差）')
axs[2].axhline(0,color='white',ls='--',alpha=.7,label='世界日付境界')
axs[2].legend(prop=f,facecolor='#182942',labelcolor='white');axs[2].set_ylabel('日付境界からの世界秒',fontproperties=f,color='white')
for a in axs:
 a.axvspan(273/60,281/60,color='#fca5a5',alpha=.18)
 a.axvspan(289/60,408/60,color='#7dd3fc',alpha=.10)
 a.axvline(409/60,color='#a7f3d0',ls=':',lw=1.5)
axs[2].set_xlabel('物理実時間 [秒]・1tick＝1/60秒',fontproperties=f,color='white')
fig.text(.06,.016,'赤帯：権限なし、青帯：有限力作用、緑点線：1回の結果確定。世界時計は24/185秒/tick。',fontproperties=f,color='#b7c8de',fontsize=10.5)
fig.tight_layout(rect=[0,.04,1,1]);fig.savefig(P/'R16-dynamic-route.png',dpi=140,facecolor=fig.get_facecolor())
