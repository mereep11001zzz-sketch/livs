import pathlib,json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
H=pathlib.Path(__file__).resolve().parent;E=H.parent/'contract/evidence'
def data(n):
 r=[x for x in map(json.loads,(E/n/'trace.jsonl').read_text().splitlines()) if x['advanced']]
 return np.array([x['tick'] for x in r]),np.array([x['actual_state'] for x in r]),np.array([x['sessions'][-1]['safety'][5] for x in r]),np.array([x['sessions'][-1]['group'][11] for x in r])
a,b,m,c=data('protect25');aa,bb,mm,cc=data('second-protect25')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False,'font.size':11})
fig,ax=plt.subplots(2,2,figsize=(13.8,8.4),layout='constrained');fig.patch.set_facecolor('#f5f7fa');fig.suptitle('R25｜共同搬送を停止・降下・再開する実測記録',fontsize=19,fontweight='bold')
ax[0,0].plot(a,b[:,64]*1000,label='R25 改修後',color='#1b7f5e',lw=2.4);ax[0,0].plot(aa,bb[:,64]*1000,label='R25 途中失敗',ls='--',color='#cf534a');ax[0,0].axvspan(1120,1600,color='#b5c5cf',alpha=.25);ax[0,0].axhline(400,color='#888',lw=.8);ax[0,0].set(ylabel='物体の実測水平変位 [mm]',title='未知の経路：現位置で停止、再観測後に搬送');ax[0,0].legend()
ax[0,1].plot(a,b[:,1],color='#1b7f5e',label='制御降下',lw=2.4);ax[0,1].plot(aa,bb[:,1],color='#cf534a',ls='--',label='途中失敗：落下');ax[0,1].set(xlim=(1100,1330),ylabel='梁の実測高さ [m]',title='支持力を維持して降ろす／以前の落下');ax[0,1].legend()
ax[1,0].plot(a,b[:,102],color='#1b7f5e',lw=2.4,label='改修後');ax[1,0].plot(aa,bb[:,102],color='#cf534a',ls='--',label='途中失敗');ax[1,0].axhline(.12,color='#333',ls=':',label='許可上限 0.12 m/s');ax[1,0].set(xlim=(1100,1330),ylabel='1 tick内の最大鉛直速度 [m/s]',title='停止後の全区間を評価（指示モードのみで除外しない）');ax[1,0].legend()
ax[1,1].step(a,m,where='post',label='現在の安全状態',color='#255fa0');ax[1,1].set(yticks=[0,1,2,3,4,5],yticklabels=['準備','搬送','停止','降下','下部支持で静定','危険失敗'],title='制御降下・静定中に搬送成果を加算しない');v=ax[1,1].twinx();v.plot(a,c,color='#1b7f5e',label='搬送適格移動 tick',lw=2.3);v.set_ylabel('累計 適格移動 tick');ax[1,1].axvspan(1120,1600,color='#b5c5cf',alpha=.25);ax[1,1].legend(loc='upper left');v.legend(loc='lower right')
for x in ax.flat:x.set_xlabel('物理 tick (60Hz)');x.grid(alpha=.16)
fig.savefig(H/'R25-protective-safety.png',dpi=135);print('R25 figure generated from actual traces')
