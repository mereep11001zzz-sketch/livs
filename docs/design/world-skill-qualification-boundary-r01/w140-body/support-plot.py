"""Actual ray/chart clearance maps, with same support footprint and scale."""
import pathlib,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=pathlib.Path(__file__).resolve().parent
s=np.load(P/'support-map.npz');a=np.load(P/'support-check.npz');w=np.load(P/'support-check-W.npz')
x=s['x_m'];z=s['z_m'];post=s['L_named_support_y_m'];skin=s['T_posterior_y_m'];reg=(abs(x[:,None])<.15)&(z[None,:]>.77)&(z[None,:]<1.01)&np.isfinite(post)&np.isfinite(skin)
cases={'T':skin,'U':a['U_posterior_y_m'],'V':a['V_posterior_y_m'],'W':w['W_posterior_y_m']}
plt.rcParams['font.family']='Noto Sans CJK JP'
fig,axs=plt.subplots(2,2,figsize=(11,9),layout='constrained')
for ax,(n,skin) in zip(axs.flat,cases.items()):
 d=np.where(reg,(post+.006-skin)*1000,np.nan)
 im=ax.imshow(d.T,origin='lower',extent=[x[0]*1000,x[-1]*1000,z[0]*1000,z[-1]*1000],cmap='RdBu_r',vmin=-22,vmax=22,interpolation='nearest');ax.set_aspect('equal');ax.set_xlim(-155,155);ax.set_ylim(765,1015);ax.set_title(n+' | 仮の6mm離隔との差');ax.set_xlabel('X mm');ax.set_ylabel('Z mm')
fig.colorbar(im,ax=axs,orientation='horizontal',label='赤：不足・青：余裕 mm（L合格ではない）',shrink=.7);fig.suptitle('WORLD140｜固定Lの後方支持代理と新外皮の距離場比較（実三角形光線）',fontsize=16)
fig.savefig(P/'WORLD140-support-map.png',dpi=105)
