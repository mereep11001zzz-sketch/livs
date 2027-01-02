from pathlib import Path
import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
P=Path(__file__).resolve().parent;D=P.parent/'body';font=fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
data=json.loads((D/'R14-NORMALIZED.json').read_text())['results'];neg=next(r for r in json.loads((D/'R14-SCALED.json').read_text())['results'] if r['steps']==480)
fig,axs=plt.subplots(2,2,figsize=(12,8));fig.patch.set_facecolor('#121e30')
for ax in axs.flat:
 ax.set_facecolor('#182942');ax.grid(alpha=.15);ax.tick_params(colors='#c4d5e9')
 for sp in ax.spines.values():sp.set_color('#58718d')
for r in sorted(data,key=lambda x:x['steps'])+[neg]:
 n=r['steps'];passed=r['terminal_hold_pass'];color={120:'#86efac',240:'#fbbf24',480:'#7dd3fc'}[n] if passed else '#fca5a5';ls='-' if passed else '--';label=f'{n}分割：停止成立' if passed else '旧480：停止未達'
 off=0;t=[];gap=[];force=[];speed=[];xx=[]
 for p in r['phases']:
  dt=p['duration_s']/n;t.extend(off+np.arange(1,len(p['history'])+1)*dt)
  gap.extend([h['gaps_m'][0]*1000 for h in p['history']]);force.extend([h['normal_force_N'][0] for h in p['history']]);speed.extend([max(abs(x) for x in h['v'])*1000 for h in p['history']]);xx.extend([h['q'][3]*1000 for h in p['history']]);off+=p['duration_s']
 for ax,y in zip(axs.flat,[xx,gap,force,np.maximum(speed,1e-8)]):ax.plot(t,y,ls,label=label,color=color,lw=2.1)
for a,title,y in zip(axs.flat,['足の滑走と前方移動','足底の離床','新しい支持足の荷重解除','全座標の最大速度'],['足首 x (mm)','足底ギャップ (mm)','法線力 (N)','速度相当 (mm/s)']):
 a.set_title(title,fontproperties=font,color='white',fontsize=15);a.set_ylabel(y,fontproperties=font,color='white');a.set_xlabel('連続計算時刻 (秒)',fontproperties=font,color='white')
axs[1,1].set_yscale('log');axs[1,1].axhline(1,color='white',ls=':',label='停止条件 1 mm/s');axs[1,1].legend(prop=font,facecolor='#182942',labelcolor='white',edgecolor='#58718d',loc='lower left')
fig.suptitle('R14 連続身体操作｜同じ姿勢状態から支持解除・脚上げ・停止',fontproperties=font,color='white',fontsize=19)
fig.text(.045,.014,'実計算された7剛体局所モデル。位置リセットなし。120/240/480比較、旧480失敗も保持。実人体ではない。',fontproperties=font,color='#c4d5e9',fontsize=11)
fig.tight_layout(rect=[0,.045,1,.95]);fig.savefig(P/'R14-body-continuity.png',dpi=130,facecolor=fig.get_facecolor())
