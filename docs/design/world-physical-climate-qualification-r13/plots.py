import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':13,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'path'})
def read(x):return json.load(open(x))
def save(fig,name):
 fig.savefig(name+'.png',dpi=145,bbox_inches='tight',facecolor='white');fig.savefig(name+'.svg',bbox_inches='tight',facecolor='white');plt.close(fig)
fig,ax=plt.subplots(figsize=(8.6,5.4));d=read('edge-comparison.json')
z=[x for x in d if x['initial_mass_ratio']==.99 and x['increment_ratio']==.005]
x=np.arange(len(z));ax.bar(x-.19,[v['r12_overflow_fraction']*100 for v in z],.38,color='#d25454',label='R12 固定粒径');ax.bar(x+.19,[v['cohort_overflow_ratio']*100 for v in z],.38,color='#138b9a',label='R13 実質量保持')
for i,r in enumerate(z):ax.text(i-.19,r['r12_overflow_fraction']*100+1,f"{r['r12_overflow_fraction']*100:.1f}%",ha='center',fontsize=11);ax.text(i+.19,1,'0%',ha='center',color='#138b9a')
ax.set_xticks(x,[str(v['B']) for v in z]);ax.set_ylim(0,111);ax.set_ylabel('上限外と判定された質量割合 [%]');ax.set_xlabel('粒径グリッド数');ax.legend(loc='upper center',bbox_to_anchor=(.5,-.15),ncol=2,fontsize=11);ax.set_title('数値上の誤った粒径超過を再現・解消',fontweight='bold',pad=14);fig.text(.1,.01,'独立した人工試験：0.990 M → 0.995 M（実際は上限 M 以下）\n全球・降雪柱の誤差が全て解消したわけではない。',fontsize=11);fig.subplots_adjust(bottom=.29);save(fig,'edge-comparison')
s=read('speed-results.json');hmap={'column_8elements':'柱状結晶の集合','droxtal':'小球状結晶','hollow_bullet_rosette':'中空ロゼット','hollow_column':'中空柱状','plate':'板状','plate_10elements':'板状結晶の集合','solid_bullet_rosette':'中実ロゼット','solid_column':'中実柱状'}
a=sorted([x for x in s if x['D']==.001 and x['T']==263.15],key=lambda x:x['candidate'])
fig,axs=plt.subplots(1,2,figsize=(10,6),sharey=True);y=np.arange(len(a))
axs[0].barh(y,[x['bulk_density'] for x in a],color='#6099c8');axs[1].barh(y,[x['candidate'] for x in a],color='#dca248')
axs[0].set_yticks(y,[hmap[x['habit']] for x in a]);axs[0].set_xlabel('見掛け密度 [kg/m³]');axs[1].set_xlabel('終端速度 [m/s]')
axs[0].set_title('同じ最大寸法でも密度が違う');axs[1].set_title('落下速度も違う')
fig.suptitle('直径1mmの氷粒：8形状の物理比較',fontweight='bold');fig.text(.17,.02,'Yang形状表 ＋ Heymsfield–Westbrook式 ｜ −10°C、800hPa\n形状は参照表上のモデルであり、自然の雪粒全ての実測ではない。',fontsize=11);fig.subplots_adjust(left=.23,bottom=.17,top=.83);save(fig,'shape-speed')
a=read('measured-breakup-results.json');fig,ax=plt.subplots(figsize=(8.8,5.8));r=sorted(a,key=lambda x:x['energy_J']);k=np.array([x['energy_J'] for x in r])*1e6
ax.errorbar(k,[x['count'] for x in r],xerr=[x['energy_error_J']*1e6 for x in r],yerr=[x['count_error'] for x in r],fmt='o',color='#1d718e',label='実験観測9件')
ax.scatter(k,[x['published_fit_measuredD'] for x in r],marker='x',s=65,color='#c74b45',label='公表係数・球表面積解釈')
ax.scatter(k,[x['projected_area_sensitivity'] for x in r],marker='^',color='#dca248',label='投影面積の感度（未採用）')
ax.axhline(3,color='#545454',ls='--',label='R12 一衝突の最大生成粒数 3')
ax.set(xscale='log',yscale='log',xlabel='衝突エネルギー [µJ]',ylabel='生成破片数',title='破砕：実験とR12・物理式の比較');ax.legend(fontsize=10,loc='upper left')
fig.text(.1,.01,'Grzegorczyk et al. 2023（樹枝状結晶付き霰、実験条件限定）\n幾何面積・破片数・エネルギーを一体で検証する必要がある。',fontsize=10);fig.subplots_adjust(bottom=.19);save(fig,'measured-breakup')
