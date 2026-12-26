import sys,json
from pathlib import Path
import numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager,colors
from matplotlib.patches import Patch
w,work,src,out=map(Path,sys.argv[1:5]);H,W=1500,3000
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
def f(base,m,k,d):return np.fromfile(base/f'{m}-{k}.bin',dtype=d).reshape(H,W)
data={k:f(p,k,'z','<i2') for k,p in [('C',w),('M',w),('L',work)]};land=f(work,'L','land','u1').astype(bool);ocean=f(work,'L','sea','u1').astype(bool);spill=f(work,'L','spill','<i4');dep=land&(spill>data['L'])
r=json.load(open(out/'terrain-review.json'));hubs=r['four_hubs'];rift=json.load(open(src/'W60-terrain-comparison.json'))['rift_patches']
fig,axs=plt.subplots(4,3,figsize=(13,13),constrained_layout=True,facecolor='#f7f5ec')
cmp=plt.cm.terrain.copy();cmp.set_bad('#86bfca')
for i,h in enumerate(hubs):
 y,x=divmod(h['cell_id'],W);cut=np.s_[y-2:y+3,x-2:x+3];m=land[cut];vr=np.concatenate([v[cut][m] for v in data.values()]);norm=colors.Normalize(vr.min(),vr.max())
 for j,(k,v) in enumerate(data.items()):
  a=axs[i,j];z=v[cut].astype('f4');z[~m]=np.nan;im=a.imshow(z,cmap=cmp,norm=norm,interpolation='nearest')
  for yy in range(5):
   for xx in range(5):
    txt=str(int(z[yy,xx])) if m[yy,xx] else '海' if ocean[cut][yy,xx] else '水'
    a.text(xx,yy,txt,ha='center',va='center',fontsize=10,color='#142c32',bbox=dict(fc='#ffffffb4',ec='none',pad=.5))
  a.add_patch(plt.Rectangle((1.5,1.5),1,1,fill=False,ec='#cf4526',lw=2.3));a.set_xticks([]);a.set_yticks([])
  a.set_title(f'{h["hub_id"]} ｜ {k} {int(v[y,x]):,}m',fontsize=13)
fig.suptitle('LIVS｜WORLD109  4拠点の地形標高比較（同じ中心セル）',fontsize=19,fontweight='bold')
fig.legend(handles=[Patch(fc='none',ec='#cf4526',lw=2,label='都市中心セル（位置不変）'),Patch(fc='#86bfca',label='海・水位未確定内陸水（標高比較外）')],loc='upper center',bbox_to_anchor=(.5,-.015),frameon=False,ncol=2,fontsize=11)
fig.savefig(out/'LIVS-WORLD109-four-hubs.png',dpi=115,bbox_inches='tight');plt.close(fig)
fig,axs=plt.subplots(2,4,figsize=(15,9),constrained_layout=True,facecolor='#f7f5ec')
for row,p in enumerate(rift):
 yy,xx=np.divmod(p['patch_mask_cell_ids'],W);y0,y1=yy.min()-4,yy.max()+5;x0,x1=xx.min()-4,xx.max()+5;cut=np.s_[y0:y1,x0:x1];m=land[cut];vr=np.concatenate([v[cut][m] for v in data.values()]);norm=colors.Normalize(vr.min(),vr.max())
 for j,(k,v) in enumerate(data.items()):
  a=axs[row,j];im=a.imshow(v[cut],norm=norm,cmap='terrain',interpolation='nearest');a.set_title(f'{p["id"]}｜{k}');a.set_axis_off()
  if k!='C':a.contour(dep[cut],levels=[.5],colors='#2079a0',linewidths=.8)
  for h in hubs:
   y,x=divmod(h['cell_id'],W)
   if y0<=y<y1 and x0<=x<x1:a.scatter(x-x0,y-y0,marker='s',edgecolor='#bd2f22',facecolor='#f8ebc2',s=30)
  if j==2:fig.colorbar(im,ax=a,shrink=.65,label='標高 m')
 a=axs[row,3];delta=data['L'][cut].astype('i4')-data['M'][cut].astype('i4');a.imshow(np.ma.masked_where(delta==0,delta),vmin=-12,vmax=12,cmap='RdBu_r',interpolation='nearest');a.set_title(f'{p["id"]}｜L−M（±12m）');a.set_axis_off()
 a.contour(dep[cut],levels=[.5],colors='#2079a0',linewidths=.8)
 for h in hubs:
  y,x=divmod(h['cell_id'],W)
  if y0<=y<y1 and x0<=x<x1:a.scatter(x-x0,y-y0,marker='s',edgecolor='#bd2f22',facecolor='#f8ebc2',s=30)
fig.suptitle('LIVS｜WORLD109  W60地溝帯候補の局所連続性調整（湖水位未決）',fontsize=18,fontweight='bold')
fig.legend(handles=[Patch(fc='none',ec='#2079a0',label='M/Lで維持する診断窪地'),Patch(fc='#f8ebc2',ec='#bd2f22',label='中心セル')],loc='upper center',bbox_to_anchor=(.5,-.015),frameon=False,ncol=2,fontsize=11)
fig.savefig(out/'LIVS-WORLD109-rift-reconciliation.png',dpi=125,bbox_inches='tight');plt.close(fig)
from PIL import Image
for p in out.glob('*.png'):Image.open(p).convert('RGB').quantize(colors=256).save(p,optimize=True)
