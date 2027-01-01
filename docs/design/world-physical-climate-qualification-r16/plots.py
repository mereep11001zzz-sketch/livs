import json,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
fonts=[f.name for f in font_manager.fontManager.ttflist if 'Noto Sans CJK JP' in f.name]
plt.rcParams.update({'font.family':fonts[0] if fonts else 'DejaVu Sans','font.size':12,'axes.spines.top':False,'axes.spines.right':False,'axes.unicode_minus':False,'figure.facecolor':'#f7fafc','axes.facecolor':'#f7fafc','text.color':'#182a3c','axes.labelcolor':'#182a3c','xtick.color':'#182a3c','ytick.color':'#182a3c','svg.fonttype':'none'})
def save(fig,name):
 fig.savefig(name+'.png',dpi=170,bbox_inches='tight');fig.savefig(name+'.svg',bbox_inches='tight');plt.close(fig)
s=json.load(open('spectral-summary.json'));w=json.load(open('weighted-summary.json'));K=[1,2,4,8]
fig,axs=plt.subplots(1,2,figsize=(12,5.5))
for ax,typ,lab in zip(axs,['single','oscillation'],['一度の昇華','湿度往復（2–32周期）']):
 def get(arr,B,K):return next(v['Nerror'] for v in arr if v['test']==typ and v['B']==B and v['K']==K)*100
 ax.plot(K,[get(s,48,k) for k in K],marker='o',lw=2.5,label='区分内の実質量群',color='#347db1')
 ax.plot(K,[get(s,48*k,1) for k in K],marker='s',lw=2,label='同等容量の固定細分',color='#14a28d')
 ax.plot(K,[get(w,48,k) for k in K],marker='^',lw=2,label='重み付き合流（局所のみ）',color='#875ca7')
 ax.axhline(3,color='#f99b45',ls='--',label='探索基準 3%');ax.set_xticks(K);ax.set_xlabel('基準48区分の群数・容量倍率');ax.set_ylabel('消失個数の最大誤差 (%)');ax.set_title(lab,loc='left',fontweight='bold');ax.grid(alpha=.2);ax.legend(fontsize=9)
fig.suptitle('粒子群を保持すると、消滅境界をより正確に通過できる',fontsize=17,fontweight='bold');fig.tight_layout();save(fig,'spectrum-convergence')
p=json.load(open('parcel-summary.json'));fig,ax=plt.subplots(figsize=(9,5.4))
for mode,lab,col in [(0,'順次交換（R15）','#8094a8'),(1,'対称順次交換','#347db1'),(2,'液相・氷相 同時解法','#14a28d')]:
 r=sorted([x for x in p if x['mode']==mode],key=lambda x:x['dt'])
 ax.plot([x['dt'] for x in r],[x['error']*100 for x in r],marker='o',lw=2.5,label=lab,color=col)
ax.set_yscale('log');ax.set_xscale('log',base=2);ax.set_xticks([1.25,2.5,5,10],['1.25','2.5','5','10']);ax.set_xlabel('世界秒／時間刻み');ax.set_ylabel('初期相質量に対する最大誤差 (%)');ax.axhline(3,color='#f99b45',ls='--',label='局所試験 3%');ax.grid(alpha=.2,which='both');ax.legend();ax.set_title('混相粒子の局所ODE比較：同時解法で大幅改善',loc='left',fontsize=17,fontweight='bold');fig.tight_layout();save(fig,'parcel-convergence')
r=json.load(open('all-column-results.json'))
fig,axs=plt.subplots(1,2,figsize=(12,5.8))
for ax,c,lab in zip(axs,['mixed_seeded','dry_snow'],['混相雲','乾燥雪']):
 for K,tm,cl,style,label in [(1,0,'#8094a8','--','平均1群・順次'),(2,0,'#347db1','--','2群・順次'),(4,0,'#875ca7','--','4群・順次'),(1,2,'#6d9b86','-','平均1群・同時'),(2,2,'#14a28d','-','2群・同時'),(2,1,'#ddb47a',':','2群・対称順次')]:
  z=sorted([x for x in r if x['case']==c and x['B']==48 and x['cohorts']==K and x['temporal_mode']==tm and x['collision_mode']==0],key=lambda x:x['dtcap'])
  if z:ax.plot([x['dtcap'] for x in z],[x['ground_total'] for x in z],marker='o',color=cl,ls=style,label=label)
 z=sorted([x for x in r if x['case']==c and x['B']==48 and x['cohorts']==2 and x['temporal_mode']==2 and x['collision_mode']==3],key=lambda x:x['dtcap'])
 if z:ax.plot([x['dtcap'] for x in z],[x['ground_total'] for x in z],marker='x',color='#cd544b',label='2群・同時・衝突なし')
 ax.set_xscale('log',base=2);ax.set_xticks([.625,1.25,2.5],['0.625','1.25','2.5']);ax.set_xlabel('世界秒／刻み');ax.set_ylabel('30世界分の地表降水 kg/m²');ax.set_title(lab,loc='left',fontweight='bold');ax.axhline(.2089657438553759 if c=='mixed_seeded' else .04501766354793779,color='#f99b45',ls='--',label='WSM6参照');ax.grid(alpha=.2);ax.legend(fontsize=8)
fig.suptitle('局所の同時解法改善だけでは、柱の降水収束は保証されない',fontsize=17,fontweight='bold');fig.tight_layout();save(fig,'column-time-convergence')
fig,axs=plt.subplots(1,2,figsize=(12,5.6))
for ax,c,lab in zip(axs,['mixed_seeded','dry_snow'],['混相雲','乾燥雪']):
 v=[x for x in r if x['case']==c and x['dtcap']==2.5 and x['collision_mode']==3 and x['temporal_mode']==0 and (c!='dry_snow' or x['shape']!='gamma')]
 x=[a for a in v if a['B']==48];x.sort(key=lambda a:a['cohorts'])
 ax.bar([a['cohorts'] for a in x],[a['ground_total'] for a in x],width=.65,color='#347db1',label='実質量群')
 for a in v:
  if a['B'] in (96,192) and a['cohorts']==1:ax.scatter([a['B']/48],[a['ground_total']],color='#14a28d',s=80,marker='D',label='固定細分' if a['B']==96 else None,zorder=5)
 ax.set_xticks([1,2,4,8]);ax.set_xlabel('48区分の容量倍率');ax.set_ylabel('30世界分の地表降水 kg/m²');ax.set_title(lab,loc='left',fontweight='bold');ax.grid(axis='y',alpha=.2);ax.legend(fontsize=10)
fig.suptitle('衝突なし：分布保持方式と同等容量の固定細分',fontsize=17,fontweight='bold');fig.tight_layout();save(fig,'capacity-comparison')
