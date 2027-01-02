#!/usr/bin/env python3
"""Actual E3 or D state136 recontact traces, no fabricated substep paths."""
import pathlib,csv,sys,math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
F='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';fp=font_manager.FontProperties(fname=F)
plt.rcParams['font.family']=fp.get_name()
BASE=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2])
names=[('slow','緩やかな再接触','#168f7e'),('rapid','急指令（速度制限あり）','#7654a6'),('no-cap','支持力なし','#d37a20'),('one-hand','片側のみ','#bb5260')]
rows=[]
for name,label,color in names:
 p=BASE/(name+'.csv');data=list(csv.DictReader(p.open()));seq=[]
 for r in data:
  a=[float(r[f'a{k}'])for k in range(136)]
  if 1600<=a[0]<=2400:seq.append(((a[0]-1600)/60,a))
 rows.append((label,color,seq))
fig,axs=plt.subplots(3,2,figsize=(12.6,9.8),layout='constrained')
fig.suptitle('R26｜同じ物体を置いてから再接触・荷重移行する実物理比較',fontproperties=fp,fontsize=19)
metrics=[('実手支持合計（N）',lambda a:a[5]+a[6]),('実台反力合計（N）',lambda a:a[7]+a[8]),('新規手接触時の最大閉じ速度（m/s）',lambda a:max(a[108],a[109])),('手と台のインパルス（N·s）',None),('手の垂直仕事累計（J）',None),('梁のCOM高さ（m）',lambda a:a[1])]
for j,(ax,(label,fn)) in enumerate(zip(axs.flat,metrics)):
 for title,col,seq in rows:
  x=[];y=[];cum=0.
  for t,a in seq:
   if j==3:v=a[112]+a[113]
   elif j==4:cum+=a[114]+a[115];v=cum
   else:v=fn(a)
   x.append(t);y.append(v)
  ax.plot(x,y,label=title,color=col,linewidth=1.5)
  if j==3:ax.plot(x,[a[122]+a[123]for _,a in seq],color=col,linestyle='--',linewidth=1.)
 ax.set_title(label,fontproperties=fp,fontsize=12);ax.set_xlabel('再接触準備開始からの物理秒',fontproperties=fp,fontsize=9);ax.grid(alpha=.23)
axs[0,0].legend(prop=fp,fontsize=8,loc='best')
axs[1,1].text(.99,.98,'実線＝手 / 点線＝台',transform=axs[1,1].transAxes,ha='right',va='top',fontproperties=fp,fontsize=9)
fig.savefig(out,dpi=155,bbox_inches='tight');plt.close(fig)
