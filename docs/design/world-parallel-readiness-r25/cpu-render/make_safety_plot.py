#!/usr/bin/env python3
"""Plot actual committed states, aligned to explicit unknown-route revision; no invented values."""
import pathlib,csv,sys,math,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.ticker import MultipleLocator
F='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
fp=font_manager.FontProperties(fname=F)
plt.rcParams['font.family']=fp.get_name()
D=pathlib.Path(sys.argv[1]);R24=pathlib.Path(sys.argv[2]);out=pathlib.Path(sys.argv[3])
rows=[]
items=[(D/'protect25','R25 最終保護制動＋下ろし','#0e917e'),(D/'protect-no-command25','R25 保護操作なし','#d37a20'),(R24/'initial-interrupt24','R24 初回失敗（旧方式）','#bb5260')]
if (D/'second-protect25').exists():items.append((D/'second-protect25','R25 第2試行・下ろし誤拒否','#7654a6'))
for path,title,col in items:
 trace=[json.loads(l)for l in(path/'trace.jsonl').read_text().splitlines()]
 pivot=next(t['tick']for t in trace if t['action']=='P' and t['observed_route']==2)
 data=list(csv.DictReader((path/'render-ledger.tsv').open(),delimiter='\t'));selected=[]
 for q in data:
  tick=int(q['tick'])
  if pivot-30<=tick<=pivot+480:
   a=[float(q[f'state{k}'])for k in range(108 if 'state107'in q else 92)]
   selected.append(((tick-pivot)/60.,a))
 rows.append((title,col,selected,pivot))
fig,axs=plt.subplots(3,2,figsize=(12.8,10.3),layout='constrained')
fig.suptitle('R25｜未知経路を観測した後の保護制動・下ろし方',fontproperties=fp,fontsize=20,fontweight='bold')
metrics=[('梁のX移動（m）',lambda a:a[64]),('水平速度（m/s）',lambda a:math.hypot(a[66],a[67])),('梁COM高さ（m）',lambda a:a[1]),('手支持反力合計（N）',lambda a:a[5]+a[6]),('手から梁への水平合力（N）',lambda a:a[68]+a[70]),('保護中の水平仕事累計（J）',None)]
for ax,(label,fn) in zip(axs.flat,metrics):
 for title,col,seq,pivot in rows:
  x=[];y=[];cum=0.
  for t,a in seq:
   if fn is None:
    if len(a)<108:continue
    if a[92]in (2,3)and t>=0:cum+=a[96]+a[97]
    v=cum
   else:v=fn(a)
   x.append(t);y.append(v)
  if x:ax.plot(x,y,label=title,color=col,linewidth=1.8)
 ax.axvline(0,color='#394a50',linestyle='--',linewidth=.9)
 ax.set_title(label,fontproperties=fp,fontsize=12);ax.set_xlabel('未知経路観測からの実物理秒',fontproperties=fp,fontsize=9);ax.grid(alpha=.23)
axs[0,0].legend(prop=fp,fontsize=8,loc='best')
fig.savefig(out,dpi=155,bbox_inches='tight');plt.close(fig)
