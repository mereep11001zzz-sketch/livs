import json,pathlib,numpy as np,matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams['font.family']='Noto Sans CJK JP'
p=pathlib.Path('.');rows={r['key']:r for r in [json.load(open(x)) for x in p.glob('parts/*.json')]}
old={x['key']:x['row'] for x in json.load(open('R20-MATCHED-CONTROLS.json'))}
fig,ax=plt.subplots(figsize=(10,6),dpi=150);fig.patch.set_facecolor('#fff')
labels=['0.01%以下','0.1%以下','1%以下'];xs=np.arange(3)
for idx,k in enumerate(['batch-001','batch-002']):
 vals=[]
 for fn in ['stiffness-source-0001-results.json','stiffness-source-001-results.json','stiffness-source-results.json']:
  r=next(r for r in json.load(open(fn)) if r['snapshot']==k and r['phase']==1 and r['threshold']==1.)
  vals.append(100*r['small_mixed_event_fraction'])
 b=ax.bar(xs+(idx-.5)*.35,vals,.32,label=f'旧R20 {".625" if idx==0 else ".3125"}秒の最終状態',color=['#397bb1','#e79436'][idx])
 ax.bar_label(b,fmt='%.1f%%',padding=3)
ax.set_xticks(xs,labels);ax.set_ylim(0,110);ax.set_ylabel('氷側の衝突要求に占める割合 (%)');ax.set_xlabel('液滴／氷粒の質量比');ax.set_title('剛性の要因：氷粒が微小水滴を集める衝突\n0.625秒で自身の個数以上を要求する氷群、両保存状態を同一条件で診断',fontsize=15,weight='bold');ax.legend(loc='upper left');ax.grid(axis='y',alpha=.24);fig.tight_layout();fig.savefig('stiffness-review.png');fig.savefig('stiffness-review.svg');plt.close(fig)
fig,ax=plt.subplots(figsize=(10,6),dpi=150)
series=[('旧20%制限','short-2','#718096'),('指数ペア生存','short-6','#397bb1'),('2群SSPRK2','rk-8','#5a9361'),('連続着氷 1%','sweep-9','#d47136'),('連続着氷 0.1%','ratio-10','#bc5482'),('連続着氷 0.01%','ratio-11','#8456bd')]
for title,pre,co in series:
 a=sorted([(r['collision_dt'],r['ground_total']) for k,r in rows.items() if k.startswith(pre+'-') and r['completed']],reverse=True)
 if a:ax.plot(*zip(*a),marker='o',label=title,color=co,linewidth=2,markersize=7)
ax.set_yscale('log');ax.set_xscale('log',base=2);ax.set_xticks([.3125,.625,1.25],['0.3125','0.625','1.25']);ax.invert_xaxis();ax.set_ylabel('地面到達した降水量 (kg/m²、対数)');ax.set_xlabel('衝突刻み (世界秒、小さいほど細かい)');ax.set_title('600世界秒・40層・32区分の同条件比較\n着氷の処理方法によって降水量が変わる。精度の証明ではない。',fontsize=15,weight='bold');ax.grid(alpha=.24,which='both');ax.legend(loc='best');fig.tight_layout();fig.savefig('column-short-review.png');fig.savefig('column-short-review.svg');plt.close(fig)
fig,ax=plt.subplots(figsize=(10,6),dpi=150)
for title,pre,co in [('旧R20 20%制限','old','#718096'),('R21 指数ペア生存','full-6','#397bb1'),('R21 正逆ペア','full-4','#5a9361'),('R21 連続着氷 1%','sweepfull-9','#d47136')]:
 a=sorted([(r['collision_dt'],r['ground_total']) for k,r in (old if pre=='old' else rows).items() if ((k!='batch-000') if pre=='old' else k.startswith(pre+'-')) and r['completed']],reverse=True)
 if a:ax.plot(*zip(*a),marker='o',label=title,color=co,linewidth=2,markersize=7)
ax.axhline(.208965743855,ls='--',color='#333',label='WSM6モデル比較（観測ではない）')
ax.set_xscale('log',base=2);ax.set_xticks([.3125,.625,1.25],['0.3125','0.625','1.25']);ax.invert_xaxis();ax.set_ylabel('地面到達した降水量 (kg/m²)');ax.set_xlabel('衝突刻み (世界秒)');ax.set_title('1800世界秒・80層・48区分の同条件比較\n数値収束とモデル間の差を別々に判定',fontsize=15,weight='bold');ax.grid(alpha=.24);ax.legend(loc='best');fig.tight_layout();fig.savefig('column-full-review.png');fig.savefig('column-full-review.svg');plt.close(fig)
