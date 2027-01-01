import json,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
fonts=[f.name for f in font_manager.fontManager.ttflist if 'Noto Sans CJK JP' in f.name]
plt.rcParams.update({'font.family':fonts[0] if fonts else 'DejaVu Sans','font.size':12,'axes.spines.top':False,'axes.spines.right':False,'axes.unicode_minus':False,'figure.facecolor':'#f7fafc','axes.facecolor':'#f7fafc','text.color':'#182a3c','axes.labelcolor':'#182a3c','xtick.color':'#182a3c','ytick.color':'#182a3c','svg.fonttype':'none'})
def save(fig,n):
 fig.savefig(n+'.png',dpi=170,bbox_inches='tight');fig.savefig(n+'.svg',bbox_inches='tight');plt.close(fig)
local=json.load(open('local-controls.json'));fig,ax=plt.subplots(figsize=(9,5.6));x=np.arange(3);w=.19
for j,(s,lab,col) in enumerate([(0,'R16 二重制限','#8094a8'),(1,'個数→熱の順序修正','#347db1'),(2,'指数型','#14a28d'),(3,'対の積分','#a16bc7')]):
 z=[next(v for v in local if v['test']=='compiled_one_pair' and v['scheme']==s and v['heat']==.3 and v['raw']==v0) for v0 in (.8,.4,.2)]
 bars=ax.bar(x+(j-1.5)*w,[v['actual'] for v in z],w,label=lab,color=col)
 ax.bar_label(bars,fmt='%.3f',fontsize=8,padding=2)
ax.axhline(.3,color='#f99b45',ls='--',label='熱許容量 0.30N');ax.set_xticks(x,['0.80N','0.40N','0.20N']);ax.set_xlabel('生の衝突要求（局所リセット）');ax.set_ylabel('実際のイベント／初期個数 N');ax.legend(ncol=2,fontsize=10);ax.set_ylim(0,.36);ax.grid(axis='y',alpha=.2);ax.set_title('個数と熱の予算を順序どおりに適用する',loc='left',fontsize=17,fontweight='bold');fig.tight_layout();save(fig,'ordered-budget')
box=json.load(open('constant-box-results.json'));fig,axs=plt.subplots(1,2,figsize=(12,5.6))
for ax,key,lab in zip(axs,['N_error','M2_error'],['総粒数','二次モーメント']):
 for s,desc,col in [(1,'順序修正・20%上限','#8094a8'),(2,'指数型','#14a28d'),(3,'対の積分','#a16bc7')]:
  z=sorted([r for r in box if r['scheme']==s and r['end']==10.],key=lambda r:r['dt'])
  ax.plot([r['dt'] for r in z],[max(r[key]*100,1e-8) for r in z],marker='o',color=col,label=desc,lw=2)
 ax.set_xscale('log',base=2);ax.set_yscale('log');ax.set_xticks([.125,.25,.5,1,2],['0.125','0.25','0.5','1','2']);ax.set_ylabel('解析解に対する相対誤差 (%)');ax.set_xlabel('時間刻み');ax.axhline(3,color='#f99b45',ls='--',label='3%基準');ax.grid(alpha=.2,which='both');ax.set_title(lab,loc='left',fontweight='bold');ax.legend(fontsize=9)
fig.suptitle('定数収集核：同じ物理式で積分方式の収束を比較',fontsize=17,fontweight='bold');fig.tight_layout();save(fig,'constant-kernel')
r=json.load(open('all-column-results.json'));fig,axs=plt.subplots(1,2,figsize=(12,6))
for ax,modes,title in zip(axs,[[(2,0,'#8094a8','順序修正'),(3,0,'#14a28d','指数型'),(4,0,'#a16bc7','対の積分')],[(3,0,'#8094a8','指数型・外側と同じ'),(3,.625,'#347db1','指数型・内側0.625秒'),(3,.3125,'#14a28d','指数型・内側0.3125秒'),(4,.625,'#a16bc7','対の積分・内側0.625秒')]],['積分方式','衝突だけを細分']):
 for s,inner,col,lab in modes:
  z=[a for a in r if a['case']=='mixed_seeded' and a['cohorts']==1 and a['collision_scheme']==s and a['collision_dt']==inner]
  if inner>0:z.extend(a for a in r if a['case']=='mixed_seeded' and a['cohorts']==1 and a['collision_scheme']==s and a['collision_dt']==0 and a['dtcap']<=inner)
  z.sort(key=lambda a:a['dtcap'])
  if z:ax.plot([a['dtcap'] for a in z],[a['ground_total'] for a in z],marker='o',color=col,label=lab,lw=2)
 ax.axhline(.2089657438553759,color='#f99b45',ls='--',label='WSM6参照');ax.set_xscale('log',base=2);ax.set_xticks([.625,1.25,2.5],['0.625','1.25','2.5']);ax.set_xlabel('外側の時間刻み（世界秒）');ax.set_ylabel('30世界分の地表降水 (kg/m²)');ax.set_title(title,loc='left',fontweight='bold');ax.grid(alpha=.2);ax.legend(fontsize=9)
fig.suptitle('混相雲の衝突積分と固定内部刻み',fontsize=17,fontweight='bold');fig.tight_layout();save(fig,'column-collision-time')
lim=json.load(open('limiter-summary.json'));fig,ax=plt.subplots(figsize=(10,5.8));x=np.arange(3);w=.21
for j,(s,lab,col) in enumerate([(2,'順序修正','#8094a8'),(3,'指数型','#14a28d'),(4,'対の積分','#a16bc7')]):
 v=next(r for r in lim if r['case']=='mixed_seeded' and r['scheme']==s and r['dt']==2.5 and r['K']==1 and r['inner']==0)
 vals=[v['cross_raw_mass'],v['cross_availability_mass'],v['cross_final_mass']]
 bars=ax.bar(x+(j-1)*w,vals,w,color=col,label=lab);ax.bar_label(bars,fmt='%.3f',fontsize=9,padding=2)
ax.set_xticks(x,['生の着氷要求','個数予算の後','熱予算の後']);ax.set_ylabel('液滴から氷へ移る候補質量 (kg/m²)');ax.set_title('混相雲の実際の制限：熱より個数の影響が大きい',loc='left',fontsize=17,fontweight='bold');ax.legend();ax.grid(axis='y',alpha=.2);fig.tight_layout();save(fig,'column-budget')
