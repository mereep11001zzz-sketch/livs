from pathlib import Path
import numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
plt.rcParams['font.family']='Noto Sans CJK JP'
plt.rcParams['axes.unicode_minus']=False
a=np.load('WARM15-year1.npz');b=np.load('OFF15-year1.npz');g=np.load('WARM15-monthly.npz')
fig,axs=plt.subplots(2,2,figsize=(10,7),layout='constrained')
fig.suptitle('LIVS｜湿潤大気・海流・海氷の連成試験（30世界日）',fontsize=15)
for ax,z,title,cm,lims,unit in [
 (axs[0,0],b['air_C'],'輸送なし：地表付近大気温度','coolwarm',(-25,30),'℃'),
 (axs[0,1],a['air_C'],'連成あり：地表付近大気温度','coolwarm',(-25,30),'℃'),
 (axs[1,0],a['air_C']-b['air_C'],'連成による温度変化','RdBu_r',(-3,3),'℃'),
 (axs[1,1],np.where(g['sea']>.05,a['ice_m'],np.nan),'連成あり：海氷厚','Blues',(0,1),'m')]:
 H,W=z.shape; lat=np.degrees(np.arcsin(np.clip(1-2*np.arange(H+1)/H,-1,1)));lon=np.linspace(-180,180,W+1)
 im=ax.pcolormesh(lon,lat,z,cmap=cm,vmin=lims[0],vmax=lims[1],shading='flat')
 ax.contour(g['lon'],g['lat'],g['land'],levels=[.5],colors='#273444',linewidths=.6)
 ax.set_xlim(-180,180);ax.set_ylim(-90,90);ax.set_xticks([-180,-90,0,90,180]);ax.set_yticks([-90,-45,0,45,90]);ax.set_title(title,fontsize=11);fig.colorbar(im,ax=ax,shrink=.85,label=unit)
fig.supxlabel('同じ初期状態・15×30等面積格子。粗い30日試算であり、気候としては未採用。',fontsize=10)
fig.savefig('LIVS-R03-30日連成比較.png',dpi=130)
plt.close(fig)
