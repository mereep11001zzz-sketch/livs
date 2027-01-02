import pathlib,csv,json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
P=pathlib.Path(__file__).resolve().parent;R=P.parent/'cpu-physics/results'
fonts=font_manager.findSystemFonts();jp=next((x for x in fonts if 'NotoSansCJK' in x),None)
if jp:font_manager.fontManager.addfont(jp);plt.rcParams['font.family']=font_manager.FontProperties(fname=jp).get_name()
plt.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':'#dce7f3','xtick.color':'#cad9e9','ytick.color':'#cad9e9','text.color':'#eaf1fa','axes.facecolor':'#182738','figure.facecolor':'#101b29','axes.edgecolor':'#486479','font.size':12})
def read(n):
 with (R/f'{n}.csv').open() as f:return np.array([[float(x)for x in row[17:]] for row in list(csv.reader(f))[1:]])
d={n:read(n) for n in ('normal-x','no-brake-cap','one-withdrawn','weak-support','premature-lower')}
fig,axs=plt.subplots(2,2,figsize=(13,8),layout='constrained');fig.suptitle('LIVS R25｜運搬中の停止・荷重・降下を実計算で照合',fontsize=21,fontweight='bold')
a=d['normal-x'];t=(a[:,0]-1120)/60;b=d['no-brake-cap'];c=d['one-withdrawn']
for name,rr,color in [('保護制動あり',a,'#56d8c2'),('制動力なし',b,'#ff8a8d')]:
 axs[0,0].plot(t,(rr[:,64]-rr[1120,64])*1000,lw=2,label=name,color=color)
 axs[0,1].plot(t,np.hypot(rr[:,66],rr[:,67]),lw=2,label=name,color=color)
axs[0,0].set(xlim=(0,.35),ylim=(-1,57),xlabel='制動開始から現実秒',ylabel='物体の追加移動 (mm)',title='0.15m/s → 約9.34mmで停止');axs[0,0].legend(facecolor='#22394f',labelcolor='white')
axs[0,1].set(xlim=(0,.35),ylim=(-.01,.17),xlabel='現実秒',ylabel='水平速度 (m/s)',title='制動力なしでは止まらない');axs[0,1].legend(facecolor='#22394f',labelcolor='white')
for rr,label,color in [(a,'正常：停止後に降下','#56d8c2'),(b,'制動なし：降下拒否','#ff8a8d'),(c,'片方が支持を撤去','#f2b562')]:axs[1,0].plot(t,rr[:,1],lw=2,label=label,color=color)
axs[1,0].axhline(.72,color='#91a2bf',ls=':',label='下部支持面');axs[1,0].set(xlim=(0,8),ylim=(.60,1.01),xlabel='現実秒',ylabel='物体高さ (m)',title='接触を保ち、下部支持面へ');axs[1,0].legend(facecolor='#22394f',labelcolor='white',fontsize=10)
axs[1,1].plot(t,a[:,7]+a[:,8],label='両者で降下：141.83N 最大',color='#56d8c2',lw=2);axs[1,1].plot(t,c[:,7]+c[:,8],label='片方撤去：1,284.47N 最大',color='#ffb763',lw=2);axs[1,1].axhline(140,color='#a5b6d0',ls=':',label='物体重140N');axs[1,1].set(xlim=(0,8),ylim=(-10,1400),xlabel='現実秒',ylabel='支持面反力 (N)',title='静止しても衝撃が大きければ安全とはしない');axs[1,1].legend(facecolor='#22394f',labelcolor='white',fontsize=10)
for ax in axs.ravel():ax.grid(alpha=.15);ax.title.set_fontsize(14)
fig.savefig(P/'R25-physical-safety.png',dpi=150,bbox_inches='tight')
