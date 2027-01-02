import pathlib,json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=pathlib.Path(__file__).parent
D=P.parent/"body"
from matplotlib import font_manager as fm
font=fm.FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
fig,axs=plt.subplots(4,1,figsize=(12,12),layout='constrained')
for n in (120,240,480):
 a=D/f'R16-robust-step-{n}.json';b=D/f'R16-reciprocal-{n}.json'
 if not a.exists():continue
 ra=json.load(open(a));ph=ra['phases']+(json.load(open(b))['phases'] if b.exists() else []);rows=[];ts=[];t0=0
 for p in ph:
  for h in p['history']:rows.append(h);ts.append(t0+(h['k']+1)*p['duration_s']/n)
  t0+=p['duration_s']
 q=np.array([h['q'] for h in rows]);ff=np.array([h['normal_force_N'] for h in rows]);v=np.array([h['v'] for h in rows])
 axs[0].plot(ts,ff[:,0],label=f'{n} 新足');axs[0].plot(ts,ff[:,1],ls='--',label=f'{n} 旧足');axs[1].plot(ts,q[:,4]-.04,label=f'{n} 新足');axs[1].plot(ts,q[:,7]-.04,ls='--',label=f'{n} 旧足');axs[2].plot(ts,q[:,5],label=f'{n} 新足');axs[2].plot(ts,q[:,8],ls='--',label=f'{n} 旧足');axs[3].plot(ts,np.maximum(np.max(abs(v),axis=1),1e-12),label=str(n))
axs[0].set_ylabel('床からの反力 [N]',fontproperties=font);axs[1].set_ylabel('足底の高さ [m]',fontproperties=font);axs[2].set_ylabel('足の側方位置 [m]',fontproperties=font);axs[3].set_ylabel('最大速度成分 [m/s]',fontproperties=font);axs[3].set_xlabel('模型の物理時間 [秒]',fontproperties=font);axs[3].set_yscale('log');axs[3].axhline(.001,color='k',ls=':',label='終端速度基準')
for a in axs:a.legend(prop=font,fontsize=8,ncol=3);a.grid(alpha=.25)
fig.suptitle('R16  荷重均等化と左右交互の側方2歩（局所数値模型・自然歩行未成立）',fontproperties=font,fontsize=17)
fig.savefig(P/'R16-body-continuity.png',dpi=150)
