import sys, json
from pathlib import Path
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch
src,work,out=map(Path,sys.argv[1:4]);H,W=1500,3000;N=H*W
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
ds={}
for n in ['old','C','M']:
 ds[n]={k:np.fromfile(work/(n+'-'+k+'.bin'),dtype=d).reshape(H,W) for k,d in [('z','<i2'),('land','u1'),('sea','u1'),('next','<i4'),('out','<i4'),('acc','<i4'),('spill','<i4')]}
A=ds['C']['land'].astype(bool)&~ds['old']['land'].astype(bool)
rids=np.zeros((H,W),np.uint8)
for k,i in [('central',1),('arabia',3)]:
 p=np.load(src/(k+'.npz'));rids[p['rows'],p['cols']]=i
p=np.load(src/'east-C2-hybrid.npz');y,x=np.where(p['added_land']);rids[p['rows'][y],p['cols'][x]]=2
fig,axs=plt.subplots(3,3,figsize=(14,13),facecolor='#f6f4ec',constrained_layout=True)
for i,name in enumerate(['中央海峡','東地中海','アラビア海峡']):
 y,x=np.where(rids==i+1);r0,r1=y.min()-15,y.max()+16;c0,c1=x.min()-15,x.max()+16;crop=np.s_[r0:r1,c0:c1]
 for j,n in enumerate(['old','C','M']):
  d=ds[n];l=d['land'][crop].astype(bool);sea=d['sea'][crop].astype(bool);id=d['out'][crop];rgb=np.full(l.shape+(3,),[.79,.87,.90])
  rgb[~(l|sea)]=[.26,.66,.73];rgb[l]=[.92,.87,.73]
  # stable outlet color from deterministic integer hash; small basin neutral.
  v,c=np.unique(id[l],return_counts=True)
  for k,size in zip(v,c):
   if size<12:continue
   col=plt.cm.Pastel1((int(k)*2654435761%1000)/1000)[:3]
   rgb[id==k]=col
  shade=d['spill'][crop]-d['z'][crop].astype('i4');rgb[l&(shade>0)]=[.80,.51,.32]
  # real diagnostic paths drawn from array; restrict to inside crop, no fake lines.
  a=axs[i,j];a.imshow(rgb,interpolation='nearest')
  cy,cx=np.where(l&(d['acc'][crop]>=30));flat=(cy+r0)*W+cx+c0;to=d['next'].ravel()[flat];ok=(to>=0)&(to//W>=r0)&(to//W<r1)&(to%W>=c0)&(to%W<c1)
  a.quiver(cx[ok],cy[ok],to[ok]%W-c0-cx[ok],to[ok]//W-r0-cy[ok],angles='xy',scale_units='xy',scale=1,color='#15546a',width=.0025,headlength=0,headwidth=0,headaxislength=0)
  a.contour(A[crop],levels=[.5],colors='#ffce31',linewidths=.6)
  a.set_axis_off();a.set_title(f'{name}｜{["旧地形","W107 C","W60重ね比較 M"][j]}',fontsize=13)
fig.suptitle('LIVS｜WORLD108 地形起因の流域・流出口比較（設計試験）',fontsize=18,fontweight='bold')
fig.legend(handles=[Patch(fc='#e7e1bb',label='小流域・他の色は異なる流域'),Patch(fc='#15546a',label='上流30セル以上の集水方向'),Patch(fc='#cc8252',label='仮の溢流高が必要な低地'),Patch(fc='#42a9ba',label='水位未確定の内陸水'),Patch(fc='none',edgecolor='#ffce31',label='W106復元陸域の境界')],loc='upper center',bbox_to_anchor=(.5,-.015),ncol=3,frameon=False,fontsize=10)
fig.savefig(out/'LIVS-WORLD108-drainage-compare.png',dpi=125,bbox_inches='tight')
from PIL import Image
p=out/'LIVS-WORLD108-drainage-compare.png';Image.open(p).convert('RGB').quantize(colors=256).save(p,optimize=True)
