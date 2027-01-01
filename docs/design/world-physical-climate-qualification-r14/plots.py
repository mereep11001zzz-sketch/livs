import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':12,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'path'})
def save(fig,n):fig.savefig(n+'.png',dpi=145,bbox_inches='tight',facecolor='white');fig.savefig(n+'.svg',bbox_inches='tight',facecolor='white');plt.close(fig)
a=json.load(open('comparison.json'));labs={'clear':'晴天','warm_cloud':'暖雲','supercooled_unseeded':'過冷却雲','mixed_seeded':'混相雲','cold_snow':'冷雪','warm_nose_snow':'暖層雪','dry_snow':'乾燥雪','homogeneous_cold':'均質凍結'}
snow=[x for x in a if x['case'] in ['cold_snow','warm_nose_snow','dry_snow']]
fig,ax=plt.subplots(figsize=(8.8,5.6));t=np.arange(len(snow));attrs=[('R12 有限粒径','R12_bounded','#d15655'),('R14 実質量保持＋旧速度','A','#6c8ac0'),('R14 形状・着氷・落下','B','#15958c'),('R14 破砕感度追加','C','#d8a142')]
for i,(name,key,col) in enumerate(attrs):
 v=[x[key]['time_s'] if x[key] else 0 for x in snow];ax.bar(t+(i-1.5)*.17,v,.17,color=col,label=name)
 for j,z in enumerate(v):
  if z<1800:ax.text(j+(i-1.5)*.17,z+35,f'{z:g}',ha='center',fontsize=9,rotation=90)
ax.axhline(1800,ls='--',color='#777');ax.set_xticks(t,[labs[x['case']] for x in snow]);ax.set_ylabel('計算が継続した世界秒');ax.set_ylim(0,2000);ax.set_title('R12の降雪柱停止を解消したか',fontweight='bold');ax.legend(loc='upper center',bbox_to_anchor=(.5,-.13),fontsize=10,ncol=2);fig.subplots_adjust(bottom=.24);save(fig,'snow-duration')
fig,ax=plt.subplots(figsize=(9.1,6));x=np.arange(len(a));spec=[('WRF参照','WRF','#303c52'),('R10','R10','#bcbec4'),('R14 実質量保持','A','#6c8ac0'),('R14 形状・着氷','B','#15958c')]
for i,(name,key,col) in enumerate(spec):
 vals=[]
 for r in a:
  obj=r[key];vals.append((obj['ground_total'] if obj['completed'] else np.nan) if isinstance(obj,dict) else (obj if obj is not None else np.nan))
 ax.bar(x+(i-1.5)*.19,vals,.19,color=col,label=name)
ax.set_xticks(x,[labs[r['case']] for r in a],rotation=35,ha='right');ax.set_ylabel('地表降水量 [kg/m²・30分]');ax.set_title('完走しても降水量が合うとは限らない',fontweight='bold');ax.legend(loc='upper left',fontsize=10);fig.text(.11,.015,'WRFはR10と同じ参照入力。雪のR14比較は有限粒径初期分布（質量・目標粒数を維持）。\n完走していない結果は棒に含めない。乾燥雪などは物理的に未合格。',fontsize=10);fig.subplots_adjust(bottom=.25);save(fig,'ground-reference')
fig,axs=plt.subplots(1,2,figsize=(10,5.6))
with np.load('column-profiles.npz') as z:
 for case,colo in [('cold_snow','#20948b'),('warm_nose_snow','#dc9d4c'),('dry_snow','#5283b2')]:
  r=next(x for x in a if x['case']==case)
  for m,ls in [('A','--'),('B','-')]:
   row=r[m]
   if not row:continue
   h=z[row['key']+'-hist'];axs[0].plot(h[:,0],h[:,6]+h[:,7],ls=ls,color=colo,label=labs[case]+(' 状態保持' if m=='A' else ' 形状追加'))
 r=next(x for x in a if x['case']=='mixed_seeded')
 if r['B']:
  h=z[r['B']['key']+'-hist'];axs[1].plot(h[:,0],h[:,9],color='#d79532',label='着氷質量（空中）');axs[1].plot(h[:,0],h[:,6]+h[:,7],color='#15958c',label='地表降水量')
for ax in axs:ax.set_xlabel('世界秒');ax.set_ylabel('質量 [kg/m²]');ax.legend(fontsize=9)
axs[0].set_title('降雪量の時間変化');axs[1].set_title('混相雲での着氷量')
fig.suptitle('状態を保持して物理過程を連成',fontweight='bold');fig.subplots_adjust(wspace=.35,top=.84);save(fig,'column-time')
c=json.load(open('controls-results.json'));g=[x for x in c if x['kind']=='merge_second_moment'];fig,ax=plt.subplots(figsize=(7.6,4.8));ax.bar([str(x['B']) for x in g],[100*x['worst_error'] for x in g],color=['#d15655' if x['worst_error']>.03 else '#15958c' for x in g]);ax.axhline(3,color='#333',ls='--',label='局所二次モーメント基準 3%');ax.set(xlabel='基準粒径区分数',ylabel='最悪相対誤差 [%]',title='区分平均の誤差は残る')
ax.legend();fig.text(.12,.01,'区分内の両端付近に質量の異なる粒が存在する人工試験。\n粒数・全質量が保存されても分布形状は失われ得る。',fontsize=10);fig.subplots_adjust(bottom=.21);save(fig,'moment-error')
