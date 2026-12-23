from pathlib import Path
import csv, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from PIL import Image
from matplotlib.lines import Line2D
P=Path(__file__).resolve().parent
B=P.parent/'livs-baseline-r03'
if not B.exists(): B=P.parent/'human-liv-baseline-r03'
f=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['axes.unicode_minus']=False
def rows(n):
 with (P/n).open() as g:return list(csv.DictReader(g))
s=rows('side-spans.csv'); a=rows('surface-to-bone.csv')
fig,ax=plt.subplots(1,2,figsize=(14,10),facecolor='#f5f4ee')
for i,id in enumerate(['M01','F01']):
 r=[x for x in s if x['individual']==id]; q=ax[i]
 im=Image.open(B/r[0]['source'])
 q.imshow(im); q.set_xlim(185,1000);q.set_ylim(1010,12)
 for j,z in enumerate(r):
  y=int(z['y_px'])
  for side,col in [('leftview','#19d5e0'),('rightview','#fbaa3c')]:
   x0=int(z[side+'_xmin_px']);x1=int(z[side+'_xmax_px'])
   q.plot([x0,x1],[y,y],color=col,lw=1.8)
   q.scatter([x0,x1],[y,y],s=15,c=col,edgecolor='#213c49',linewidth=.5)
  q.text(861,y, f"{j+1:02}  {float(z['leftview_span_mm']):.0f}/{float(z['rightview_span_mm']):.0f}",fontsize=9,va='center',color='#173c4f',bbox=dict(facecolor='#fffdf8',edgecolor='none',alpha=.87,pad=2))
 q.set_title(id+'  左側面 / 右側面',fontproperties=f,fontsize=19,color='#173c4f')
 q.axis('off')
fig.suptitle('側面候補の輪郭を数値で照合｜10高さ × 2個体',fontproperties=f,fontsize=24,color='#173c4f',y=.97)
fig.text(.5,.065,'青＝解剖学的左、橙＝右、数字＝仮身長換算mm（左 / 右）',fontproperties=f,fontsize=14,ha='center',color='#173c4f')
fig.text(.5,.035,'目視で各端点 ±8px程度・撮影姿勢や衣服・腕の遮蔽を含む。真の断面厚や実寸の証明ではない。',fontproperties=f,fontsize=13,ha='center',color='#8b4e2a')
fig.subplots_adjust(left=.025,right=.99,top=.9,bottom=.1,wspace=.04)
fig.savefig(P/'side-span-review.jpg',dpi=135,pil_kwargs={'quality':92});plt.close(fig)
fig,axes=plt.subplots(1,2,figsize=(12,5.6),facecolor='#f5f4ee')
for q,id in zip(axes,['M01','F01']):
 r=[x for x in a if x['individual']==id]; ys=list(range(len(r)))
 q.axvline(0,color='#173c4f',lw=1)
 for y,z in zip(ys,r):
  d=float(z['bone_minus_surface_mm']); u=float(z['surface_visual_uncertainty_mm'])
  q.barh(y,d,color='#bc654a' if abs(d)>20 else '#668b8e',height=.5)
  q.errorbar(d,y,xerr=u,fmt='o',color='#323c47',markersize=3,capsize=4)
  q.text(d+(3 if d>0 else -3),y-.24,f'{d:+.1f}',ha='left' if d>0 else 'right',va='bottom',fontsize=10)
 q.set_yticks(ys,[x['surface_proxy'] for x in r],fontproperties=f,fontsize=11)
 q.invert_yaxis();q.set_xlim(-70,70);q.grid(axis='x',alpha=.2);q.set_axisbelow(True)
 q.set_title(id,fontproperties=f,fontsize=18,color='#173c4f')
 q.set_xlabel('旧骨格仮Z − 体表の画像換算Z (mm)',fontproperties=f,fontsize=10)
fig.suptitle('原画補完の体表と旧骨格仮座標の高さ差',fontproperties=f,fontsize=21,color='#173c4f')
fig.text(.5,.04,'差は定義・姿勢・投影差を含む。点の移動を確定するものではない。誤差棒は目視±5pxのみ。',fontproperties=f,fontsize=10,ha='center',color='#8b4e2a')
fig.subplots_adjust(left=.1,right=.95,top=.82,bottom=.19,wspace=.38)
fig.savefig(P/'surface-bone-review.png',dpi=150);plt.close(fig)
