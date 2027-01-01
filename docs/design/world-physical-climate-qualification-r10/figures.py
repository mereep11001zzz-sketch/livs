import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'figure.facecolor':'#f7f9fc','axes.facecolor':'white','axes.grid':True,'grid.alpha':.2})
def read(n):return json.load(open(n))
def save(fig,name):
 fig.savefig(name+'.png',dpi=165,bbox_inches='tight',facecolor=fig.get_facecolor());fig.savefig(name+'.svg',bbox_inches='tight',facecolor=fig.get_facecolor());plt.close(fig)
M=read('mixed-results.json');C=read('mixed-constant-results.json');W=read('wsm6-results.json');R=read('radiation-results.json');A=read('audit-results.json')
fig,axs=plt.subplots(1,2,figsize=(12,5.6),layout='constrained')
for seed,color,ls in [(0.,'#999999','--'),(.0001,'#1689b6','-')]:
 q=next(x for x in M['local_controls'] if x['T']==263.15 and x['seed']==seed and x['RH_water']==1.);h=np.array(q['history'])
 axs[0].plot(h[:,0]/60,h[:,2]*1000,color=color,ls=ls,lw=2,label='液滴・氷核'+('あり' if seed else 'なし'))
 axs[0].plot(h[:,0]/60,h[:,4]*1000,color=('#2449a1' if seed else '#c4c4c4'),ls=ls,lw=2,label='氷晶・氷核'+('あり' if seed else 'なし'))
axs[0].set(title='−10°C・水に対して飽和',xlabel='世界内経過（分）',ylabel='乾燥空気1kgあたりの水（g）');axs[0].legend(fontsize=9)
cases=['warm_cloud','supercooled_unseeded','mixed_seeded','cold_snow','warm_nose_snow','dry_snow','homogeneous_cold']
names=['暖雲','過冷却水','混相雲','寒冷降雪','暖層・雪→雨','乾燥降雪','極低温']
get=lambda rows,case:next(x for x in rows if x['case']==case and x['n']==80 and x.get('dtcap',x.get('dt'))==2.5)
x=np.arange(len(cases));ax=axs[1];ax.bar(x-.25,[get(C['rows'],c)['ground_total'] for c in cases],.24,color='#b4bac6',label='定速候補')
ax.bar(x,[get(M['rows'],c)['ground_total'] for c in cases],.24,color='#1689b6',label='粒径分布候補')
ax.bar(x+.25,[get(W,c)['ground_total'] for c in cases],.24,color='#e29c46',label='WRF WSM6（実行）')
ax.set(title='同じ柱・30分後の地表降水量',ylabel='水換算 kg/m²',xticks=x,xticklabels=names);ax.tick_params(axis='x',labelrotation=35);ax.legend(fontsize=9)
fig.suptitle('LIVS R10｜混相雲と降雪・融解の独立検証',fontsize=18,fontweight='bold');save(fig,'mixed-precipitation')
fig,axs=plt.subplots(1,2,figsize=(12,5.6),layout='constrained')
rr=R['rows'];idx=[next(i for i,r in enumerate(rr) if r['target_T']==265 and r['path_g_m2']==100 and r['ice_fraction']==f and r['rel_um']==12) for f in [0.,.5,1.]]
clear=next(i for i,r in enumerate(rr) if r['target_T']==265 and r['path_g_m2']==0)
lw=np.array(R['boundaries']['lw256-72']);sw=np.array(R['boundaries']['sw224-72'])
xx=np.arange(3);ax=axs[0]
ax.bar(xx-.19,sw[idx,1]-sw[clear,1],.38,color='#e29c46',label='地表日射')
ax.bar(xx+.19,lw[idx,1]-lw[clear,1],.38,color='#1689b6',label='地表赤外放射')
ax.set(xticks=xx,xticklabels=['液滴100%','液滴50%＋氷50%','氷晶100%'],ylabel='晴天との差（W/m²）',title='同量の雲100 g/m²・約−8°C');ax.axhline(0,color='#555',lw=.8);ax.legend()
names=['LW 36 固定','LW 36 雲保持','LW 24 雲保持','SW 12 固定','SW 12 雲保持','SW 6 雲保持']
keys=['lw128-36','lw128-36-adaptive','lw128-24-adaptive','sw112-12','sw112-12-adaptive','sw112-6-adaptive']
ss={x['key']:x for x in A['allsky_screen']};val=[abs(ss[x]['mean_absorption_bias']) for x in keys]
ax=axs[1];ax.barh(np.arange(6),val,color=['#1689b6' if ss[k]['passes'] else '#df8665' for k in keys]);ax.axvline(1,color='#444',ls='--',label='柱の平均熱収支基準');ax.set(yticks=np.arange(6),yticklabels=names,xlabel='平均柱吸収の偏りの絶対値（W/m²）',title='72層の放射参照との比較');ax.invert_yaxis();ax.legend(fontsize=9)
for y,v in enumerate(val):ax.text(v+.08,y,f'{v:.2f}',va='center',fontsize=10)
fig.suptitle('LIVS R10｜雲の相・位置で変わる放射',fontsize=18,fontweight='bold');save(fig,'cloud-radiation-comparison')
fig,axs=plt.subplots(1,2,figsize=(12,5.5),layout='constrained')
p=np.load('mixed-profiles.npz')
for ax,case,title in [(axs[0],'cold_snow','寒冷柱：雪が地表まで落ちる'),(axs[1],'warm_nose_snow','暖層あり：雪が融けて雨になる')]:
 data=p[case+'-80-2.5-prof'];z=(np.arange(80)+.5)*3000/80
 for j,col in [(0,'#a5afc8'),(15,'#1689b6'),(30,'#193f87')]:
  ax.plot(data[j,4]*1000,z/1000,lw=2,color=col,label=f'雪 {j}分')
  if case=='warm_nose_snow':ax.plot(data[j,2]*1000,z/1000,lw=1.7,color=('#ab9d9d' if j==0 else '#d88745' if j==15 else '#ae512f'),ls='--',label=f'雨 {j}分')
 ax.set(title=title,xlabel='乾燥空気1kgあたり（g）',ylabel='高度（km）');ax.legend(fontsize=8,ncols=2)
fig.suptitle('LIVS R10｜雪と雨の鉛直分布（計算値）',fontsize=18,fontweight='bold');save(fig,'snow-vertical')
