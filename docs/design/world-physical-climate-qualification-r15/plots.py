import json,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
fonts=[f.name for f in font_manager.fontManager.ttflist if 'Noto Sans CJK JP' in f.name]
plt.rcParams.update({'font.family':fonts[0] if fonts else 'DejaVu Sans','font.size':12,'axes.spines.top':False,'axes.spines.right':False,'axes.unicode_minus':False,'figure.facecolor':'#f7fafc','axes.facecolor':'#f7fafc','text.color':'#182a3c','axes.labelcolor':'#182a3c','xtick.color':'#182a3c','ytick.color':'#182a3c','svg.fonttype':'none'})
def save(fig,name):
 fig.savefig(name+'.png',dpi=170,bbox_inches='tight');fig.savefig(name+'.svg',bbox_inches='tight');plt.close(fig)
r=json.load(open('comparison.json'));labels={'clear':'晴天','warm_cloud':'暖雲','supercooled_unseeded':'過冷却雲','mixed_seeded':'混相雲','cold_snow':'冷雪','warm_nose_snow':'暖層雪','dry_snow':'乾燥雪','homogeneous_cold':'低温凍結'}
fig,ax=plt.subplots(figsize=(11,6.5));x=np.arange(len(r));width=.15
for j,(key,lab,color) in enumerate([('R14','旧R14','#8094a8'),('R15_v2','R15 球形通風','#347db1'),('R15_v4','R15 氷凝集代理','#14a28d'),('R15_v5','R15 相全体処理','#a16bc7'),('WRF','WSM6参照','#f99b45')]):
 v=[a.get(key,np.nan) for a in r];ax.bar(x+(j-2)*width,v,width,label=lab,color=color)
ax.set_xticks(x,[labels[a['case']] for a in r],rotation=22);ax.set_ylabel('30世界分の地表降水 (kg/m²)');ax.legend(ncol=2,loc='upper left');ax.set_title('降水柱の物理比較：乾燥雪の過剰降水は残る',loc='left',fontweight='bold',fontsize=17,pad=15);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True);fig.text(.12,.0,'同じ有限初期粒径の雪ケース。欠損棒は未実行。WSM6は観測値ではなくモデル参照。',fontsize=11);fig.tight_layout();save(fig,'ground-comparison')
d=sorted(json.load(open('dry-factorial.json')),key=lambda x:(x['vapor_mode'],x['settle_mode']))
fig,axs=plt.subplots(1,2,figsize=(12,6),gridspec_kw={'width_ratios':[1.2,1]})
modes=['旧R14','熱・拡散のみ','球形通風','氷 C=.3D','氷凝集代理'];x=np.arange(5)
for j,(settle,label,color) in enumerate([(-1,'HW10落下','#347db1'),(0,'旧代理落下','#14a28d')]):
 b=[next(a for a in d if a['vapor_mode']==k and a['settle_mode']==settle) for k in range(5)]
 vals=[a['ground'] for a in b];bars=axs[0].bar(x+(j-.5)*.36,vals,.36,color=color,label=label);axs[0].bar_label(bars,fmt='%.3f',fontsize=8,padding=2)
 axs[1].bar(x+(j-.5)*.36,[-a['net_transfer'] for a in b],.36,color=color,label=label)
axs[0].axhline(.0450176635,color='#ed8b3a',ls='--',label='WSM6 0.045');axs[0].set_ylabel('地表の雪 (kg/m²)');axs[1].set_ylabel('水蒸気への正味戻り (kg/m²)');
for ax in axs:
 ax.set_xticks(x,modes,rotation=30,ha='right');ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True);ax.legend(fontsize=10)
fig.suptitle('乾燥雪：昇華と落下速度を独立に変更（衝突なし）',fontweight='bold',fontsize=17);fig.tight_layout();save(fig,'dry-factorial')
refs=json.load(open('reference-results.json'));fig,ax=plt.subplots(figsize=(9,5.5))
for mode,lab,cl in [(1,'無通風・球形','#8094a8'),(2,'球形通風','#347db1'),(3,'C=.3D','#b886ca'),(4,'氷凝集代理','#14a28d')]:
 a=[r for r in refs if r.get('mode')==mode];ax.plot([r['X'] for r in a],[r['combined'] for r in a],marker='o',label=lab,color=cl,lw=2)
ax.fill_between([13.2,16.6],.6,1.9,color='#f99b45',alpha=.18,label='報告された感度範囲 0.6–1.9');ax.scatter([14.9],[1.3],marker='D',s=70,color='#f99b45',label='Field 2008 推定 1.3',zorder=5);ax.set_xlabel('無次元通風変数 X');ax.set_ylabel('通風係数 × 無次元拡散容量');ax.legend(fontsize=10,ncol=2);ax.grid(alpha=.2);ax.set_title('航空機観測に基づく集約推定との比較',loc='left',fontsize=17,fontweight='bold');fig.tight_layout();save(fig,'field-aggregate')
s=json.load(open('spectral-results.json'));fig,ax=plt.subplots(figsize=(9,5.4));B=[32,48,64,96]
for k,lab,col in [('number_abs_error','個数の最大誤差','#347db1'),('mass_abs_error','質量の最大誤差','#14a28d')]:
 ax.plot(B,[max(x[k] for x in s if x['B']==b)*100 for b in B],marker='o',linewidth=2.5,label=lab,color=col)
ax.axhline(3,color='#f99b45',linestyle='--',label='試験基準 3%');ax.set_xlabel('名目粒径区分数');ax.set_ylabel('初期総量に対する誤差 (%)');ax.set_xticks(B);ax.grid(alpha=.2);ax.legend();ax.set_title('粒径分布を区分平均にすると消失粒数がずれる',loc='left',fontsize=17,fontweight='bold');fig.tight_layout();save(fig,'spectral-error')
