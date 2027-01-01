import json,numpy as np,matplotlib
matplotlib.use('Agg');import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':12,'axes.unicode_minus':False,'figure.facecolor':'#f9fafb','axes.facecolor':'#fff','axes.spines.top':False,'axes.spines.right':False})
R=json.load(open('radiation-comparison-results.json'));H=json.load(open('hydrostatic-results.json'));B=json.load(open('buoyancy-results.json'));C=json.load(open('coupling-results.json'))
fig,ax=plt.subplots(2,1,figsize=(8,8.4),layout='constrained')
for i,kind in enumerate(('lw','sw')):
 for g,c in zip(([256,128] if kind=='lw' else [224,112]),['#64748b','#087f8c']):
  a=sorted([z for z in R['rows'] if z['kind']==kind and z['gpoints']==g],key=lambda z:z['layers'])
  x=[z['layers'] for z in a];y=[z['max_experiment_endpoint_weighted_rmse'] for z in a];h=[z['max_experiment_coarse_layer_heat_rmse'] for z in a]
  ax[i].plot(x,y,'-o',label=f'{g} g点：境界フラックス',color=c);ax[i].plot(x,h,'--s',label=f'{g} g点：層加熱',color=c,alpha=.75)
 ax[i].axhline(5,color='#d97706',ls=':',label='境界RMSE 5（試験基準）');ax[i].axhline(3,color='#b91c1c',ls=':',label='層加熱RMSE 3（試験基準）')
 ax[i].set(xscale='log',xticks=[3,4,5,6,15,30,60] if kind=='sw' else [3,6,10,12,15,30,60],ylabel='最悪条件のRMSE (W/m²)',xlabel='放射計算の層数',title=('長波：15層未満は不合格' if kind=='lw' else '短波：4層まで限定基準内'))
 ax[i].set_xticklabels([3,4,5,6,15,30,60] if kind=='sw' else [3,6,10,12,15,30,60]);ax[i].xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter());ax[i].grid(alpha=.18);ax[i].legend(ncol=2,fontsize=9)
fig.suptitle('R08 実行した参照放射モデルの解像度比較\n地球100地点・18条件／全球気候の採用ではない',fontweight='bold',fontsize=16);fig.savefig('radiation-resolution.png',dpi=150);fig.savefig('radiation-resolution.svg');plt.close(fig)
fig,ax=plt.subplots(2,1,figsize=(8,8.4),layout='constrained')
v=[z for z in H['rows'] if z['category']=='R07_matched' and z['surface_T_K']==288.];x=np.arange(3);cs=['#64748b','#0f766e','#d97706','#b91c1c']
for z,c in zip(v,cs):
 label={0.:'等温',.8:'安定',1.:'中立',1.2:'不安定'}[z['slope']];ax[0].plot(x,z['before_theta_K'],'--o',color=c,alpha=.65,label=f'{label} 前');ax[0].plot(x,z['after_theta_K'],'-s',color=c,label=f'{label} 後')
ax[0].set(xticks=x,xticklabels=['下層','中層','上層'],ylabel='乾燥温位 (K)',title='① R07と同じ圧力：乾燥安定・中立は交換しない');ax[0].legend(ncol=2,fontsize=9);ax[0].grid(alpha=.2)
x=np.arange(4);vals=[z['methods']['mixture_cp']['buoyancy_m_s2_if_unsaturated'] for z in B['rows'][:4]]
ax[1].bar(x,vals,color=['#64748b','#087f8c','#d97706','#087f8c']);ax[1].axhline(0,color='#444');ax[1].set(xticks=x,xticklabels=['乾燥','4→2 g/kg','9→1 g/kg','1→9 g/kg'],ylabel='持ち上げた空気の浮力 (m/s²)',title='② 湿潤非飽和：MSEだけでは安定を誤判定')
ax[1].annotate('旧MSE式では誤って不安定',xy=(1,vals[1]),xytext=(.25,-.052),arrowprops={'arrowstyle':'->','color':'#333'},fontsize=10);ax[1].grid(axis='y',alpha=.2)
fig.suptitle('R08 鉛直熱力学・浮力の独立検証\n乾燥調整と未飽和判定の限定検証',fontweight='bold',fontsize=16);fig.savefig('vertical-thermodynamics.png',dpi=150);fig.savefig('vertical-thermodynamics.svg');plt.close(fig)
fig,ax=plt.subplots(2,1,figsize=(8,7),layout='constrained')
labels=['長波15／短波4','長波30／短波6','長波30／短波4'];keys=['reduced','balanced30_6','balanced30_4'];x=np.arange(3)
v=[C['comparisons'][k]['weighted_column_heating_bias_W_m2'] for k in keys]
ax[0].bar(x,v,color=['#d97706','#087f8c','#64748b']);ax[0].set(xticks=x,xticklabels=labels,title='① 現代100地点：大気柱の放射加熱偏差',ylabel='全60層参照との差 (W/m²)');ax[0].bar_label(ax[0].containers[0],fmt='%.3f');ax[0].grid(axis='y',alpha=.18)
v=[1000*C['comparisons'][k]['mass_weighted_temperature_RMSE_K_after_600s'] for k in keys]
ax[1].bar(x,v,color=['#d97706','#087f8c','#64748b']);ax[1].set(xticks=x,xticklabels=labels,title='② 600世界秒の温度変化差：質量重み',ylabel='参照との差 (mK)');ax[1].bar_label(ax[1].containers[0],fmt='%.3f');ax[1].grid(axis='y',alpha=.18)
fig.suptitle('放射と静力学の1ステップ接続\n400条件のエネルギー保存／全球再計算なし',fontweight='bold',fontsize=16);fig.savefig('coupling-comparison.png',dpi=150);fig.savefig('coupling-comparison.svg');plt.close(fig)
