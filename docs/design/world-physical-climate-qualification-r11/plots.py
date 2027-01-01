import json,numpy as np,matplotlib.pyplot as plt
from pathlib import Path
plt.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False,'font.size':12,'svg.fonttype':'path','figure.facecolor':'white'})
def save(fig,name):
 fig.savefig(name+'.png',dpi=170,bbox_inches='tight');fig.savefig(name+'.svg',bbox_inches='tight');plt.close(fig)
A=json.load(open('audit-results.json'));p=json.load(open('particle-controls.json'));rad=json.load(open('precip-radiation-results.json'));opt=json.load(open('optical-controls.json'))
names={'clear':'晴天','warm_cloud':'暖雲','supercooled_unseeded':'過冷却','mixed_seeded':'混相','cold_snow':'冷雪','warm_nose_snow':'暖層通過','dry_snow':'乾燥雪','homogeneous_cold':'均質凍結'}
r=[x for x in A['reference_compare'] if x['method']=='mono'];x=np.arange(len(r));fig,ax=plt.subplots(figsize=(10,5.4));a=ax.bar(x-.25,[v['WRF'] for v in r],.25,label='WRF WSM6 (R10)',color='#697c9b');ax.bar(x,[v['R10_moment'] for v in r],.25,label='R10 粒径分布',color='#a9b8c5')
for i,v in enumerate(r):
 if v['R11'] is None:ax.text(i+.25,.055,'中断',rotation=90,ha='center',color='#b22a37',fontsize=11,fontweight='bold')
 else:ax.bar(i+.25,v['R11'],.25,color='#179d9a',label='R11 単一代表粒径' if i==0 else None)
s=[v for v in A['reference_compare'] if v['method']=='separate' and v['case']=='cold_snow'][0];i=4;ax.scatter(i+.25,s['R11'],marker='D',s=80,color='#dc8a25',label='R11 質量・数の別速度（冷雪）',zorder=5)
ax.set_xticks(x,[names[v['case']] for v in r]);ax.set_ylabel('30世界分の地上降水量 (kg/m²)');ax.set_title('同じ入力で比較：保存則が成立しても降水量は未合格',fontweight='bold');ax.legend(loc='upper left',fontsize=10);ax.grid(axis='y',alpha=.22);ax.set_ylim(0,1.48);fig.text(.08,.01,'中断は30分の降水量として扱わない。WRFとの差は実測観測との差ではない。',fontsize=11);fig.tight_layout(rect=[0,.04,1,1]);save(fig,'precipitation-comparison')
fig,ax=plt.subplots(figsize=(9,5.3));ss=[v for v in p['sorting'] if v['t']==40 and v['bins']==1600];x=np.arange(3);width=.23
ax.bar(x-width,[v['ref_mass']*100 for v in ss],width,label='質量の到達率（参照積分）',color='#3b79ab')
ax.bar(x,[v['ref_number']*100 for v in ss],width,label='個数の到達率（参照積分）',color='#159e91')
ax.bar(x+width,[v['same_speed_number']*100 for v in ss],width,label='個数を質量と同速度扱い',color='#d78755')
ax.set_xticks(x,['雨','雪','固定速度対照']);ax.set_ylabel('40世界秒で地上へ届く割合 (%)');ax.set_title('粒の大きさで落下が分かれる：質量と個数は別々に運ぶ',fontweight='bold');ax.legend(fontsize=11);ax.grid(axis='y',alpha=.2);fig.tight_layout();save(fig,'particle-sorting')
fig,axs=plt.subplots(1,2,figsize=(10.5,5),sharex=True)
for sp,color,label in [('rain','#3b79ab','液滴（雨）'),('snow','#159e91','氷柱状粒子（雪の代理）')]:
 rr=[x for x in rad['imposed'] if x['path_g_m2']==100 and x['species']==sp and x['re_um']>=100]
 xs=[x['re_um'] for x in rr]
 axs[0].plot(xs,[-x['sw']['delta_surface_down'] for x in rr],'-o',label=label,color=color,lw=2.5)
 axs[1].plot(xs,[x['lw']['delta_surface_down'] for x in rr],'-o',label=label,color=color,lw=2.5)
for ax,t,y in zip(axs,['日射の減少','下向き赤外放射の増加'],['減少量 (W/m²)','増加量 (W/m²)']):
 ax.set_title(t,fontweight='bold');ax.set_xlabel('光学有効半径 (µm)');ax.set_ylabel(y);ax.grid(alpha=.2);ax.set_xticks([100,300,800])
axs[0].legend(loc='upper right',fontsize=9);fig.suptitle('同じ水・氷の量（100 g/m²）でも粒径で放射が変わる',fontweight='bold');fig.text(.08,.01,'公表された広粒径光学表＋RRTMGP の計算。氷柱状粒子は現実の雪の凝集体そのものではない。',fontsize=10);fig.tight_layout(rect=[0,.04,1,.93]);save(fig,'precipitation-radiation')
fig,ax=plt.subplots(figsize=(9,4.8));h=[v for v in opt['habits'] if v['supported'] and v['target_Dv_um']==1000 and abs(v['wavelength_um']-.55)<.02]
labels={'solid_column':'柱状','plate':'板状','column_8elements':'8柱集合','plate_10elements':'10板集合','droxtal':'塊状'}
ax.bar([labels[v['habit']] for v in h],[v['ext_m2kg'] for v in h],color=['#4b8abb','#199c95','#83a3b8','#cade99','#dfac6a'])
for i,v in enumerate(h):ax.text(i,v['ext_m2kg']+.3,f"{v['ext_m2kg']:.2f}",ha='center')
ax.set_ylim(0,16.5);ax.set_ylabel('質量消散係数 (m²/kg)');ax.set_title('同じ氷体積でも形によって光の遮られ方が異なる',fontweight='bold');ax.grid(axis='y',alpha=.22);fig.text(.09,.015,'Yang et al. (2013) 原データ、体積球相当直径1 mm、可視光0.55 µm付近。形状表にない粒子は外挿しない。',fontsize=10);fig.tight_layout(rect=[0,.05,1,1]);save(fig,'ice-habit-optics')
