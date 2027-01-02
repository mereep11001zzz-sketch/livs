from pathlib import Path
import json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
P=Path(__file__).resolve().parent;f=fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
def trace(name):
 d=P.parent/'contract/evidence'/name
 return list({x['tick']:x for x in map(json.loads,(d/'trace.jsonl').read_text().splitlines())}.values())
a=trace('A-finish');s=trace('A-strict');v=trace('A-revoke')
t=lambda r:[x['tick']/60 for x in r]
fig,axs=plt.subplots(3,1,figsize=(11,10),sharex=True,gridspec_kw={'height_ratios':[2,1.3,1.5]});fig.patch.set_facecolor('#121e30')
for ax in axs:
 ax.set_facecolor('#182942');ax.grid(alpha=.15);ax.tick_params(colors='#d2e3f0')
 for sp in ax.spines.values():sp.set_color('#58718d')
axs[0].plot(t(a),[x['bodies'][2]['pose'][0] for x in a],color='#7dd3fc',lw=2,label='同一リヴ身体 X')
axs[0].plot(t(a),[x['bodies'][2]['pose'][2] for x in a],color='#a7f3d0',lw=2,label='身体 Z（既存完了）')
for r,c,l in [(a,'#fbbf24','家具 Z（既存完了）'),(s,'#fb7185','家具 Z（期限打切り）')]:axs[0].plot(t(r),[x['bodies'][3]['pose'][2] for x in r],color=c,lw=2,label=l)
axs[0].set_ylabel('実位置 [mm]',fontproperties=f,color='white');axs[0].legend(prop=f,facecolor='#182942',labelcolor='white',ncol=2)
axs[0].set_title('R17 実エンジン｜同じ身体・作用・地域の年越し',fontproperties=f,color='white',fontsize=17)
for r,c,label in [(a,'#a7f3d0','完了許可：予約'),(s,'#fb7185','期限打切り：予約'),(a,'#fbbf24','完了記録（許可側）')]:
 key=(lambda x:x['effect'][3]) if label.startswith('完了記録') else (lambda x:x['window'][4]!=0)
 axs[1].step(t(r),[int(key(x)) for x in r],where='post',color=c,label=label,lw=2)
axs[1].legend(prop=f,facecolor='#182942',labelcolor='white',ncol=3,loc='upper left');axs[1].set_yticks([0,1])
world=[(x['clock'][2]-5832828000)/185 for x in a]
axs[2].plot(t(a),world,color='#a7f3d0',lw=2.8,label='共通世界時刻（会場の年越しからの秒差）')
axs[2].axhline(0,color='white',ls='--',alpha=.7)
axs[2].legend(prop=f,facecolor='#182942',labelcolor='white');axs[2].set_ylabel('年越しからの世界秒',fontproperties=f,color='white')
for ax in axs:
 ax.axvspan(273/60,281/60,color='#fca5a5',alpha=.18)
 ax.axvline(350/60,color='#fbbf24',ls='--',lw=1.5)
 ax.axvline(409/60,color='#a7f3d0',ls=':',lw=1.5)
axs[2].set_xlabel('物理実時間 [秒]・1tick＝1/60秒',fontproperties=f,color='white')
fig.text(.06,.016,'黄色破線＝会場の年越し。緑点線＝完了許可側だけの結果確定。閲覧者の暦は別でも進行は一致。',fontproperties=f,color='#b7c8de',fontsize=10.5)
fig.tight_layout(rect=[0,.04,1,1]);fig.savefig(P/'R17-dynamic-route.png',dpi=140,facecolor=fig.get_facecolor())
