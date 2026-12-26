import numpy as np,json,matplotlib,pathlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt,font_manager
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':12,'figure.facecolor':'#f8f9fa'})
root=pathlib.Path(__file__).resolve().parents[1]; j=[json.load(open(root/p/'sphere-review.json')) for p in ('w118-sphere','w118-sphere-flux')]
fig,ax=plt.subplots(2,2,figsize=(13,8.2),dpi=150,layout='constrained')
colors=['#b85d50','#276e9d'];labs=['基準：全成分に音速ベース散逸','改善：音響方向・輸送を分離']
for t,c,l in zip(j,colors,labs):
 w=t['results']['acoustic_convergence']; x=[a['cells'] for a in w]
 ax[0,0].loglog(x,[a['mass_error_normalized'] for a in w],marker='o',color=c,label=l)
 w=t['results']['rotating_jet']; x=[a['cells'] for a in w]
 ax[0,1].plot(x,[a['velocity_rms_error_m_s'] for a in w],marker='o',color=c,label=l)
 ax[1,0].plot(x,[abs(a['absolute_axial_angular_momentum_rel_change'])*100 for a in w],marker='o',color=c,label=l)
ax[0,0].set(title='球面音波｜細かくすると誤差が減る',xlabel='球面セル数',ylabel='面密度の正規化誤差');ax[0,0].legend(fontsize=9)
ax[0,1].axhline(1,ls='--',color='#555',label='合格 1m/s以下');ax[0,1].set(title='6時間の風速誤差',xlabel='球面セル数',ylabel='RMS誤差 m/s');ax[0,1].set_xscale('log');ax[0,1].legend(fontsize=9)
ax[1,0].axhline(.1,ls='--',color='#555',label='合格 0.1%以下');ax[1,0].set(title='6時間の軸角運動量｜まだ未達',xlabel='球面セル数',ylabel='変化の絶対値 %');ax[1,0].set_xscale('log');ax[1,0].set_yscale('log');ax[1,0].legend(fontsize=9)
v=json.load(open(root/'w118-vertical/review.json')); cks=v['checks']; q=[x for x in cks if 'analytic refinement' in x['name']]
for k,c,l in zip(q,['#266a92','#d08039'],['質量交換','顕熱交換']): ax[1,1].loglog([1,2,4,8],k['error'],marker='o',color=c,label=l)
ax[1,1].set(title='独立した鉛直交換｜解析解への収束',xlabel='時間分割倍率',ylabel='誤差（各試験の正規化値）');ax[1,1].legend()
for a in ax.flat:a.grid(True,alpha=.25)
fig.suptitle('WORLD118｜球面大気の運動量と独立鉛直保存試験\n水平 18/20 → 19/20　鉛直 24/24　気候モデルへの正式採用は保留',fontsize=17,weight='bold')
fig.savefig(root/'w118-root/LIVS-WORLD118-dynamics.png',bbox_inches='tight')
