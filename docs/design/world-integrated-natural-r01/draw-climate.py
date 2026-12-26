"""Plot old W58 and W109 new candidate actual globe climate outputs."""
import sys,pathlib,json,numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import LogNorm,TwoSlopeNorm
from matplotlib.patches import Patch
p,q,out=map(pathlib.Path,sys.argv[1:4]);a=np.load(p);b=np.load(q)
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']=font_manager.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name()
fig,axs=plt.subplots(2,2,figsize=(13,7.5),constrained_layout=False)
oldp=a['precip'].sum(0);newp=b['precip'].sum(0);oldT=a['temperature'].mean(0);newT=b['temperature'].mean(0)
def world(ax,ar,mask,title,cmap,norm):
 a=np.ma.masked_where(~mask,ar);m=ax.imshow(a,cmap=cmap,norm=norm,interpolation='nearest');ax.set_facecolor('#24465d');ax.set_title(title,fontsize=13);ax.set_xticks([]);ax.set_yticks([]);return m
l0=a['land_fraction']>.5;l1=b['land_fraction']>.5
ma=world(axs[0,0],np.maximum(oldp,1),l0,'旧W58｜年間降水候補','YlGnBu',LogNorm(5,4000));world(axs[0,1],np.maximum(newp,1),l1,'新地形｜年間降水候補','YlGnBu',LogNorm(5,4000))
dif=newp-oldp;dT=newT-oldT
lim=max(10,float(np.percentile(np.abs(dif[l0&l1]),99)));md=world(axs[1,0],dif,l0&l1,'共通陸域｜降水の差','BrBG',TwoSlopeNorm(vmin=-lim,vcenter=0,vmax=lim))
tl=max(.1,float(np.percentile(np.abs(dT[l0&l1]),99)));mt=world(axs[1,1],dT,l0&l1,'共通陸域｜気温の差','RdBu_r',TwoSlopeNorm(vmin=-tl,vcenter=0,vmax=tl))
for ax in axs.flat:ax.contour(l1,levels=[.5],colors='#393c3a',linewidths=.25,alpha=.6)
fig.suptitle('LIVS｜WORLD109 同じ地形・海流から気候を再計算',fontsize=19,weight='bold',y=.98)
fig.subplots_adjust(top=.88,bottom=.12,left=.04,right=.96,hspace=.40,wspace=.13)
fig.colorbar(ma,ax=axs[0,:].tolist(),orientation='horizontal',shrink=.6,pad=.03,aspect=45,label='mm／モデル年')
fig.colorbar(md,ax=axs[1,0],orientation='horizontal',shrink=.8,pad=.035,aspect=38,label='mm／モデル年（99%域で表示）')
fig.colorbar(mt,ax=axs[1,1],orientation='horizontal',shrink=.8,pad=.035,aspect=38,label='°C（99%域で表示）')
fig.text(.5,.02,'候補気候計算の出力。実測気象・実流量・56日暦の累計ではない。',ha='center',fontsize=11)
fig.savefig(out,dpi=160,bbox_inches='tight');plt.close(fig)
