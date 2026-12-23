import numpy as np
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.colors import ListedColormap
import csv
plt.rcParams["font.family"]=FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc").get_name()
plt.rcParams["axes.unicode_minus"]=False
m=np.load("aligned-masks.npz")
for person,h in [("M01",1800),("F01",1700)]:
 a=m[person+"_front-back_A"];b=m[person+"_front-back_B"];c=m[person+"_left-right_A"];d=m[person+"_left-right_B"]
 x=(a&b)&(c&d).any(1)[:,None];y=(c&d)&(a&b).any(1)[:,None]
 fig=plt.figure(figsize=(13,8),layout="constrained");fig.patch.set_facecolor("#edf2f6")
 gs=fig.add_gridspec(2,5,width_ratios=[1.05,1.05,1,1,1])
 cm=ListedColormap(["#ffffff","#a9bac7","#ce7463","#278871"])
 for ax,aa,bb,common,title in [(fig.add_subplot(gs[:,0]),a,b,x,"正面対反転背面"),(fig.add_subplot(gs[:,1]),c,d,y,"左右側対反転")]:
  img=np.zeros_like(aa,dtype=np.uint8);img[aa|bb]=2;img[common]=3
  # exact two views' loss, crop to visible range
  xx=np.flatnonzero((aa|bb).any(axis=0));ax.imshow(img[:,max(0,xx[0]-10):xx[-1]+11],cmap=cm,vmin=0,vmax=3,interpolation="nearest",aspect="equal",extent=[(max(0,xx[0]-10)-299.5)*2,(xx[-1]+11-299.5)*2,0,h])
  for f in [.94,.83,.75,.60,.51,.43]:ax.axhline(h*f,color="#36495a",lw=.6,ls="--")
  ax.set(title=title,xlabel="画面横 [mm換算]",ylabel="仮高さ [mm]")
 for k,(lab,f) in enumerate([("頭",.94),("肩",.83),("胸",.75),("腰",.60),("骨盤帯",.51),("大腿帯",.43)]):
  i=int(round((h-h*f)/2));ax=fig.add_subplot(gs[k//3,2+k%3])
  outer=(a[i]|b[i])[:,None]&(c[i]|d[i])[None,:]
  q=x[i,:,None]&y[i,None,:]
  z=np.zeros_like(q,dtype=np.uint8);z[outer]=2;z[q]=3
  inds=np.where(outer)
  if len(inds[0]):
   loX,hiX=max(0,inds[0].min()-8),min(600,inds[0].max()+9);loY,hiY=max(0,inds[1].min()-8),min(600,inds[1].max()+9)
   ax.imshow(z[loX:hiX,loY:hiY],cmap=cm,vmin=0,vmax=3,interpolation="nearest",aspect="equal",extent=[(loY-299.5)*2,(hiY-299.5)*2,(hiX-299.5)*2,(loX-299.5)*2])
  ax.set(title=f"{lab} {h-i*2}mm",xlabel="側 [mm]",ylabel="正 [mm]");ax.grid(alpha=.12)
 fig.suptitle(f"LIVS {person}｜四面候補の共通制約と最大占有範囲\n緑＝四面で許されるセル、赤＝独立候補または緩い和集合にのみ存在　※人体の表面・真の断面ではない",fontsize=16,fontweight="bold")
 fig.savefig(person+"-envelope.png",dpi=112)
