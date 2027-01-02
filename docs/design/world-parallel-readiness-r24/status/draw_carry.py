import pathlib,csv,json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle
import numpy as np
P=pathlib.Path(__file__).resolve().parent;R=P.parent/'cpu-physics/results'
fonts=font_manager.findSystemFonts()
jp=next((x for x in fonts if 'NotoSansCJK' in x),None)
if jp:font_manager.fontManager.addfont(jp);plt.rcParams['font.family']=font_manager.FontProperties(fname=jp).get_name()
plt.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':'#dce7f3','xtick.color':'#cad9e9','ytick.color':'#cad9e9','text.color':'#eaf1fa','axes.facecolor':'#182738','figure.facecolor':'#101b29','axes.edgecolor':'#486479','font.size':12})
cols={'x':'#5ed6c3','z':'#7eafff','diagonal':'#bca6ff','blocked':'#ffb763','weak':'#ff777d','withdraw':'#eeb0aa','replan':'#f3d76c','no-horizontal-cap':'#acb7c0'}
def read(n):
 with (R/f'{n}.csv').open() as f:return np.array([[float(x)for x in row[16:]] for row in list(csv.reader(f))[1:]])
d={n:read(n) for n in cols}
fig,ax=plt.subplots(2,2,figsize=(13,8),layout='constrained')
fig.suptitle('LIVS R24｜同じ物体を支えて運ぶ：実計算の結果',fontsize=22,fontweight='bold')
for n in ['x','z','diagonal','replan','blocked']:
 a=d[n];ax[0,0].plot(a[1020:,64],a[1020:,65],color=cols[n],lw=2,label={'x':'横40cm','z':'前後25cm','diagonal':'斜め','replan':'途中再判断','blocked':'障害物'}[n]);ax[0,0].scatter(*a[-1,64:66],color=cols[n])
ax[0,0].set(xlabel='物体の横移動 (m)',ylabel='前後移動 (m)',title='実際の物体軌跡（指示位置ではない）');ax[0,0].legend(facecolor='#22394f',labelcolor='white',fontsize=10)
for n in ['x','weak','blocked','withdraw','no-horizontal-cap']:
 a=d[n];t=(a[:,0]-1020)/60;ax[0,1].plot(t,a[:,90],color=cols[n],label={'x':'正常','weak':'弱脚：成功資格0','blocked':'接触で停止','withdraw':'同意撤回相当の停止指示','no-horizontal-cap':'水平権限なし'}[n],lw=2)
ax[0,1].set(xlim=(0,10),xlabel='運搬開始から現実秒',ylabel='移動距離 (m)',title='動けても共同成果が認められるとは限らない');ax[0,1].legend(facecolor='#22394f',labelcolor='white',fontsize=9)
a=d['x'];t=(a[:,0]-1020)/60;ax[1,0].plot(t,a[:,68],label='左手・水平力',color='#5ed6c3');ax[1,0].plot(t,a[:,70],label='右手・水平力',color='#7eafff');ax[1,0].plot(t,a[:,72],label='左脚・地面の水平反力',color='#f4d16f',alpha=.8);ax[1,0].plot(t,a[:,74],label='右脚・地面の水平反力',color='#ffa969',alpha=.8)
ax[1,0].set(xlim=(0,6),ylim=(-95,100),xlabel='現実秒',ylabel='力 (N)',title='手の作用・反作用と地面支持の台帳');ax[1,0].legend(facecolor='#22394f',labelcolor='white',fontsize=9)
for k,n in enumerate(['x','weak','blocked','withdraw']):
 a=d[n];t=(a[:,0]-1020)/60;mask=(a[:,91]>0)&(np.hypot(a[:,66],a[:,67])>.001)
 ax[1,1].fill_between(t,k,k+.7,where=mask,color=cols[n],step='post');ax[1,1].text(-.05,k+.3,{'x':'正常','weak':'弱脚','blocked':'障害','withdraw':'撤去'}[n],ha='right',va='center',fontsize=10)
ax[1,1].set(xlim=(0,10),ylim=(-.2,4),yticks=[],xlabel='現実秒',title='現在の接触・支持が成立した移動のみ色付き')
for a in ax.ravel():a.grid(alpha=.15);a.title.set_fontsize(14)
fig.savefig(P/'R24-physical-carry.png',dpi=150,bbox_inches='tight')
