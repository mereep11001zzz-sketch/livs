import matplotlib
matplotlib.use('Agg')
import numpy as np,json,pathlib
from matplotlib import pyplot as plt,font_manager
from matplotlib.colors import TwoSlopeNorm
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':10,'figure.facecolor':'#f8f9fa','axes.facecolor':'#f8f9fa'})
p=pathlib.Path('/tmp/livs-w117-dynamics');out=pathlib.Path('/tmp/livs-w117-root');z=np.load(p/'benchmark-arrays.npz');r=json.load(open(p/'test-review.json'));G=9.80665
fig,ax=plt.subplots(2,3,figsize=(14,8.5),dpi=145,layout='constrained')
X=z['pulse_X_m']/1000;Y=z['pulse_Y_m']/1000;U=z['pulse_states'];secs=z['pulse_seconds'];lim=max(1,float(np.abs(G*U[:,0]-101325).max()/100))
for a,k in zip(ax[0],[0,1,2]):
 q=U[k];pres=(G*q[0]-101325)/100
 im=a.pcolormesh(X,Y,pres,cmap='RdBu_r',norm=TwoSlopeNorm(vmin=-lim,vcenter=0,vmax=lim),shading='auto')
 sl=(slice(None,None,6),slice(None,None,6));a.quiver(X[sl],Y[sl],(q[1]/q[0])[sl],(q[2]/q[0])[sl],color='#243547',scale=35)
 a.set_title(f'気圧波・{secs[k]/60:.0f}分');a.set_xlabel('km');a.set_ylabel('km');a.set_aspect('equal')
fig.colorbar(im,ax=list(ax[0]),shrink=.8,label='地表気圧偏差 hPa')
a=ax[1,0]
for k,c in [(64,'#be9366'),(128,'#658bc0'),(256,'#318674')]:
 x=z['acoustic_x_'+str(k)]/1000;a.plot(x,z['acoustic_solution_'+str(k)],color=c,label=f'{k}セル')
x=z['acoustic_x_256']/1000;a.plot(x,np.sin(2*np.pi*x/640),color='#1e2632',ls='--',label='線形理論')
a.set_title('気圧波1周期後・解像度収束');a.set_xlabel('距離 km');a.set_ylabel('相対圧力振幅');a.legend(frameon=False,ncol=2,fontsize=8);a.grid(alpha=.2)
a=ax[1,1];e=[r['details']['acoustic_'+str(k)]['relative_L2_of_linear_amplitude'] for k in [64,128,256]]
b=a.bar(['64','128','256'],e,color=['#be9366','#658bc0','#318674']);a.bar_label(b,fmt='%.3f',padding=3);a.set_ylim(0,max(e)*1.3);a.set_title('線形波の誤差が減少');a.set_xlabel('セル数');a.set_ylabel('振幅で規格化したL2誤差');a.grid(axis='y',alpha=.2)
a=ax[1,2];d=(z['sphere_convergent_final_Pa']-z['sphere_convergent_initial_Pa'])/100;lim2=np.abs(d).max();im=a.imshow(d,extent=(-180,180,-1,1),origin='lower',cmap='RdBu_r',norm=TwoSlopeNorm(vmin=-lim2,vcenter=0,vmax=lim2),aspect='auto');a.set_yticks(np.sin(np.radians([-60,-30,0,30,60])),['60S','30S','0','30N','60N']);a.set_xticks([-180,0,180]);a.set_title('球面の質量保存・収束風を6時間指定\n圧力は変化、風の反作用は未計算',fontsize=10);fig.colorbar(im,ax=a,shrink=.72,label='圧力差 hPa')
fig.suptitle('WORLD117｜自作保存型大気の小規模基準試験\n24項目合格＋独立14項目合格／全球気候・鉛直熱収支は未実装',fontsize=15,weight='bold')
fig.savefig(out/'LIVS-WORLD117-dynamics.png',bbox_inches='tight');plt.close(fig)
