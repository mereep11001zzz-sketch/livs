import pathlib,json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=pathlib.Path(__file__).parent
D=P.parent/"body"
from matplotlib import font_manager as fm
font=fm.FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
fig,axs=plt.subplots(4,1,figsize=(12,12),layout='constrained')
for n in [120,240,480]:
 paths=[D/f'R15-near-load-{n}.json',D/f'R15-release-320-{n}.json',D/f'R15-anchor-{n}.json']
 if not all(p.exists() for p in paths):continue
 r,s,u=[json.loads(p.read_text()) for p in paths];phases=[]
 for ph in r['phases']:
  phases.append(ph)
  if ph['name']=='transfer':break
 phases+=s['phases']+u['phases'];t0=0.;ts=[];rows=[]
 for ph in phases:
  for row in ph['history']:ts.append(t0+(row['k']+1)*ph['duration_s']/n);rows.append(row)
  t0+=ph['duration_s']
 q=np.array([h['q'] for h in rows]);v=np.array([h['v'] for h in rows]);ff=np.array([h['normal_force_N'] for h in rows])
 axs[0].plot(ts,ff[:,0],label=f'{n} 新足');axs[0].plot(ts,ff[:,1],ls='--',label=f'{n} 旧足')
 axs[1].plot(ts,q[:,4]-.04,label=f'{n} 新足');axs[1].plot(ts,q[:,7]-.04,ls='--',label=f'{n} 旧足')
 axs[2].plot(ts,q[:,6],label=f'{n} 旧足');axs[3].plot(ts,np.maximum(np.max(abs(v),axis=1),1e-12),label=str(n))
axs[0].set_ylabel('床・足台からの反力 [N]',fontproperties=font);axs[1].set_ylabel('足底の高さ [m]',fontproperties=font);axs[2].set_ylabel('旧足の前後位置 [m]',fontproperties=font);axs[3].set_ylabel('最大速度成分 [m/s]',fontproperties=font);axs[3].set_xlabel('模型の物理時間 [秒]',fontproperties=font);axs[3].set_yscale('log');axs[3].axhline(.001,color='k',ls=':',label='終端速度の閾値')
for a in axs:a.grid(alpha=.25);a.legend(prop=font,ncol=3,fontsize=8)
fig.suptitle('R15  段差降り・荷重移行・両足接地と停止（7剛体の局所模型）',fontproperties=font,fontsize=17)
fig.savefig(P/'R15-body-continuity.png',dpi=150)
