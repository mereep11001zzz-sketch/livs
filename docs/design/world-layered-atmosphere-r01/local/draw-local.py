#!/usr/bin/env python3
"""Visualize frozen local fields; diagnostic coefficients, NOT precipitation."""
import sys,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager,colors
from matplotlib.patches import Patch
S,O,Wk=map(Path,sys.argv[1:4]);CH,CW=300,600
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
rep=json.load(open(O/'actual-local-review.json'));a=np.load(O/'regional-local-fields.npz');ry=a['coarse_row'];rx=a['coarse_col']
gr={}
for k in a.files:
 if k in ['coarse_row','coarse_col']:continue
 v=a[k];f=np.full(v.shape[:-1]+(CH,CW),np.nan);f[...,ry,rx]=v;gr[k]=f
l=gr['coarse_land_fraction'];r0,r1=ry.min(),ry.max()+1;c0,c1=rx.min(),rx.max()+1;crop=np.s_[r0:r1,c0:c1]
fig,axs=plt.subplots(3,3,figsize=(15,13),constrained_layout=True,facecolor='#f8f4eb')
for i,(field,label) in enumerate([('lift','未解像上昇交換率'),('lee','未解像下降交換率'),('cooling','低地の海風冷却 °C')]):
 L=gr['L_'+field][1];D=gr['D_'+field][1]
 vmax=max(.005,float(np.nanpercentile(np.abs(np.concatenate([L[crop].ravel(),D[crop].ravel()])),99)))
 diff=D-L;dx=max(.003,float(np.nanmax(np.abs(diff[crop]))))
 for j,(data,title) in enumerate([(L,'L地形'),(D,'D地形'),(diff,'D−L')]):
  a=axs[i,j]
  if j<2:im=a.imshow((data if field!='cooling' else -data)[crop],cmap='YlGnBu',vmin=0,vmax=vmax,interpolation='nearest')
  else:im=a.imshow(data[crop],cmap='RdBu_r',norm=colors.TwoSlopeNorm(vmin=-dx,vcenter=0,vmax=dx),interpolation='nearest')
  a.contour(l[crop],levels=[.01],colors='#777568',linewidths=.45);a.set_axis_off();a.set_title(f'{label}｜{title}')
  for name,t in rep['transects'].items():
   ss=t['samples'];x=[p['coarse_col']-c0 for p in ss];y=[p['coarse_row']-r0 for p in ss];a.plot(x,y,color='#be402d',lw=.9);a.annotate(name,(x[-1],y[-1]),fontsize=7,color='#613023',bbox=dict(fc='white',alpha=.85,ec='none',pad=.6))
  if j==1:fig.colorbar(im,ax=axs[i,:2],orientation='horizontal',shrink=.6,pad=.005,label='冷却の絶対値 °C' if field=='cooling' else '1ステップの追加交換率')
  if j==2:fig.colorbar(im,ax=a,orientation='horizontal',shrink=.7,pad=.005,label='差（D−L）')
fig.suptitle('LIVS｜WORLD112 局地地形・海接触の追加係数（夏季、旧温度風入力）',fontsize=18,fontweight='bold')
fig.savefig(O/'LIVS-WORLD112-local-fields-map.png',dpi=125);plt.close(fig)
fig,axs=plt.subplots(2,3,figsize=(16,8),constrained_layout=True,facecolor='#f8f4eb')
for i,(name,t) in enumerate(rep['transects'].items()):
 ss=t['samples'];x=np.array([p['distance_along_km'] for p in ss]);L=np.array([p['L_height_m'] if p['medium']=='land' else np.nan for p in ss]);D=np.array([p['D_height_m'] if p['medium']=='land' else np.nan for p in ss])
 a=axs[i,0];a.plot(x,L,label='L',color='#99979b',lw=2);a.plot(x,D,label='D',color='#b36a38',lw=2);a.fill_between(x,0,np.nan_to_num(D),where=np.isfinite(D),color='#b3c39c',alpha=.5);a.set_ylim(0,1150);a.set_xlim(0,x[-1]);a.set_ylabel('標高 m');a.set_title(name+'｜地形')
 a.legend(fontsize=9)
 a=axs[i,1]
 for mode,col in [('L','#777f90'),('D','#b03f32')]:
  up=np.array([p[mode]['lift'][1] for p in ss]);down=np.array([p[mode]['lee'][1] for p in ss]);a.plot(x,up,color=col,lw=2,label=mode+' 上昇');a.plot(x,down,color=col,lw=1.7,ls='--',label=mode+' 下降')
 a.set_xlim(0,x[-1]);a.set_ylim(bottom=0);a.set_title(name+'｜夏季局地交換率');a.legend(fontsize=9)
 a=axs[i,2]
 for mode,col in [('L','#777f90'),('D','#1979a0')]:
  cool=np.array([p[mode]['cooling'][1] for p in ss]);a.plot(x,cool,color=col,lw=2,label=mode)
 a.set_xlim(0,x[-1]);a.set_ylabel('温度補正 °C');a.set_title(name+'｜夏季海風冷却');a.legend(fontsize=9)
 for a in axs[i]:
  a.set_xlabel('固定断面距離 km')
  for k in range(len(ss)-1):
   if ss[k]['medium']=='ocean':a.axvspan(x[k],x[k+1],fc='#a6d1e1',ec='none',alpha=.3)
fig.suptitle('LIVS｜WORLD112 同じ地理断面に共通の局所交換・冷却式を適用',fontsize=18,fontweight='bold')
fig.savefig(O/'LIVS-WORLD112-local-transects.png',dpi=130);plt.close(fig)
from PIL import Image
for p in O.glob('*.png'):Image.open(p).convert('RGB').quantize(colors=256).save(p,optimize=True)
