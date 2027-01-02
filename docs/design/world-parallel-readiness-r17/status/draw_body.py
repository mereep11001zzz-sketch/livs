from pathlib import Path
import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
P=Path(__file__).resolve().parent;B=P.parent/'body';f=fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
fig,axs=plt.subplots(3,1,figsize=(11,9),layout='constrained')
for name,style,color,label in [('uniform-1-old-120','--','#718096','旧20.4秒（120）'),('optimized-fast-0.25-old-120','-','#3182ce','8.7秒（120）'),('optimized-fast-0.25-old-240','-','#23a79a','8.7秒（240）'),('optimized-fast-0.25-old-480','-','#ed8936','8.7秒（480）')]:
 r=json.load(open(B/f'R17-{name}.json'));rows=[];ts=[];t0=0
 for p in r['phases']:
  for h in p['history']:rows.append(h);ts.append(t0+(h['k']+1)*p['duration_s']/r['steps'])
  t0+=p['duration_s']
 q=np.array([h['q'] for h in rows]);ff=np.array([h['normal_force_N'] for h in rows]);v=np.array([h['v'] for h in rows])
 axs[0].plot(ts,ff[:,0],ls=style,c=color,lw=1.5,label=label)
 axs[0].plot(ts,ff[:,1],ls=':',c=color,lw=1.5)
 axs[1].plot(ts,q[:,4]-.04,ls=style,c=color,lw=1.5,label=label)
 axs[1].plot(ts,q[:,7]-.04,ls=':',c=color,lw=1.5)
 axs[2].plot(ts,np.maximum(np.max(abs(v),axis=1),1e-12),ls=style,c=color,lw=1.5,label=label)
axs[0].set_ylabel('床反力 [N]',fontproperties=f);axs[1].set_ylabel('足底高さ [m]',fontproperties=f);axs[2].set_ylabel('最大速度成分 [m/s]',fontproperties=f);axs[2].set_xlabel('模型の物理時間 [秒]',fontproperties=f);axs[2].set_yscale('log');axs[2].axhline(.001,color='k',ls=':',label='終端速度基準')
for a in axs:a.legend(prop=f,fontsize=8,ncol=2);a.grid(alpha=.25)
fig.suptitle('R17  同じ身体模型の側方一歩を短縮（20.4秒→8.7秒）\n支持・浮遊・再接地・停止を比較。自然歩行や実人体とは別。',fontproperties=f,fontsize=16)
fig.savefig(P/'R17-body-continuity.png',dpi=150)
