#!/usr/bin/env python3
"""Actual engine initial vs corrected recontact/transfer trace. State and authority remain separate."""
import pathlib,json,sys,math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
F='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';fp=font_manager.FontProperties(fname=F);plt.rcParams['font.family']=fp.get_name()
E=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2])
rows=[]
items=[('initial-protect26','R26 初回失敗（落下）','#b74e5c'),('protect26','R26 修正最終','#0d8f7e')]
if (E/'second-protect26').exists():items.append(('second-protect26','R26 第2試行（再接触未成立）','#7654a6'))
for name,label,col in items:
 p=E/name/'trace.jsonl';trace=[json.loads(l)for l in p.read_text().splitlines()];pivot=next(t['tick']for t in trace if t['action']=='P'and t['observed_route']==2)
 seq=[((x['tick']-pivot)/60.,x['actual_state'],x['sessions'][-1]['contact_gate'])for x in trace if x['advanced'] and x['tick']>=pivot-30]
 rows.append((label,col,seq))
fig,axs=plt.subplots(3,2,figsize=(12.6,9.8),layout='constrained')
fig.suptitle('R26｜制御下ろしから再接触・荷重移行・権限回復まで（実行台帳）',fontproperties=fp,fontsize=18)
metrics=[('梁COM高さ（m）',lambda a,g:a[1]),('梁垂直速度の絶対最大（m/s）',lambda a,g:a[102]),('台実ピーク反力（N）',lambda a,g:a[128]),('手支持・台平均反力（N）',None),('手力発生時の閉じ速度（m/s）',lambda a,g:max(a[108],a[109])),('接触ゲートの実状態番号',lambda a,g:g[5] if g else 0)]
for j,(ax,(label,fn)) in enumerate(zip(axs.flat,metrics)):
 for title,col,seq in rows:
  t=[v[0]for v in seq];base=[v[1]for v in seq]
  y=[(sum(a[5:7])if j==3 else fn(a,g))for _,a,g in seq]
  if j==5:ax.step(t,y,label=title,color=col,where='post',linewidth=1.4)
  else:ax.plot(t,y,label=title,color=col,linewidth=1.4)
  if j==3:ax.plot(t,[sum(a[7:9])for a in base],color=col,linestyle='--',linewidth=1.)
 ax.axvline(0,color='#64737a',linestyle='--',linewidth=.9)
 ax.set_title(label,fontproperties=fp,fontsize=12);ax.set_xlabel('経路無効化からの実物理秒',fontproperties=fp,fontsize=9);ax.grid(alpha=.22)
axs[0,0].legend(prop=fp,fontsize=8,loc='best');axs[1,1].text(.98,.98,'実線＝手／点線＝台',transform=axs[1,1].transAxes,ha='right',va='top',fontproperties=fp,fontsize=9)
fig.savefig(out,dpi=155,bbox_inches='tight');plt.close(fig)
