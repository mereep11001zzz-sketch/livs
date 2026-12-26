import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib import font_manager
src,out=map(Path,sys.argv[1:3]); w=np.load(src/'elevation-candidate.npz');z=w['height_m'].copy();old=w['landmask'].copy();p=np.load(src/'island-patch.npz');r0,r1,c0,c1=p['crop'];z[r0:r1,c0:c1]=p['height_m'];old[r0:r1,c0:c1]=p['landmask']
t=np.load(src/'combined-land-topology.npz');land=t['landmask'];A=land&~old
v={}
for k in 'ABC':
 p=np.load(out/f'terrain-{k}-patch.npz');v[k]=z.copy();v[k][p['rows'],p['cols']]=p['height_m']
try:font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
except:pass
fig,axs=plt.subplots(3,3,figsize=(14,11),facecolor='#f7f5ed',constrained_layout=True)
for i,(name,path) in enumerate([('中央海峡','central.npz'),('東地中海','east-C2-hybrid.npz'),('アラビア海峡','arabia.npz')]):
 p=np.load(src/path)
 if i==1:
  rr,cc=np.where(p['added_land']);rr,cc=p['rows'][rr],p['cols'][cc]
 else:rr,cc=p['rows'],p['cols']
 r0,r1=rr.min()-18,rr.max()+19;c0,c1=cc.min()-18,cc.max()+19
 crop=np.s_[r0:r1,c0:c1]
 for j,k in enumerate('ABC'):
  ax=axs[i,j];data=v[k][crop].astype(float);data[data==-32768]=np.nan
  im=ax.imshow(data,cmap='terrain',norm=TwoSlopeNorm(vmin=-5000,vcenter=0,vmax=2800),interpolation='nearest')
  ax.contour(A[crop],levels=[.5],colors='#fff000',linewidths=.6)
  ix=ax.set_title(f'{name} / {k}',fontsize=12)
  ax.set_axis_off()
fig.colorbar(im,ax=axs.ravel().tolist(),orientation='horizontal',shrink=.58,pad=.01,label='標高・水深（m）')
fig.suptitle('LIVS｜WORLD107 新陸域の標高と沿岸水深比較（設計候補）',fontsize=19,fontweight='bold')
fig.savefig(out/'LIVS-WORLD107-terrain-compare.png',dpi=125)
