import json,numpy as np,matplotlib
matplotlib.use('Agg');import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':12,'axes.unicode_minus':False,'figure.facecolor':'#f9fafb','axes.facecolor':'#fff','axes.spines.top':False,'axes.spines.right':False})
J=lambda n:json.load(open(n));P=J('parcel-results.json');C=J('cloud-optics-results.json');I=J('ice-results.json');S=J('SUMMARY.json')
fig,ax=plt.subplots(2,1,figsize=(8,8),layout='constrained')
b=P['loaded_control'];x=np.arange(3);v=[b['B_retained'],b['B_fallout'],b['B_wrong_omit_loading']]
ax[0].bar(x,v,color=['#087f8c','#d97706','#b91c1c']);ax[0].axhline(0,color='#333');ax[0].set(xticks=x,xticklabels=['液水保持','液水を輸出','液水荷重を無視（誤り）'],ylabel='700hPaでの浮力 (m/s²)',title='① 温度差約0.03Kでも浮力の符号が反転');ax[0].set_ylim(-.023,.023);ax[0].bar_label(ax[0].containers[0],fmt='%.4f',padding=3);ax[0].grid(axis='y',alpha=.18)
a=np.load('profile-plumes.npz')
for name,ls in [('BOMEX','-'),('RICO','--')]:
 for e,col in [(0,'#64748b'),(.001,'#d97706'),(.002,'#087f8c')]:
  m=a[f'{name}-20-{e}'];ax[1].plot(m[:,6]*1000,m[:,0],ls=ls,color=col,label=f'{name} 混合 {e*1000:g}/km')
ax[1].set(xlabel='保持した雲液水 (g/kg乾燥空気)',ylabel='高度 (m)',title='② 公開初期プロファイルでの条件付き上昇');ax[1].legend(ncol=2,fontsize=9);ax[1].grid(alpha=.2)
fig.suptitle('R09 飽和上昇・雲・浮力\n実際の雲面積・雨量を予報したものではない',fontsize=16,fontweight='bold');fig.savefig('parcel-comparison.png',dpi=150);fig.savefig('parcel-comparison.svg');plt.close(fig)
fig,ax=plt.subplots(2,1,figsize=(8,8),layout='constrained')
hist=np.load('rain-history.npz');w=np.load('wrf-history.npz');tv=np.load('tvd-rain-history.npz')
for case,color in [('rain_dry','#d97706'),('rain_humid','#087f8c'),('cloud_dry','#b91c1c'),('cloud_humid','#64748b')]:
 a=hist[f'{case}-80-2.5'];b=w[f'{case}-80-2.5-double'];label={'rain_dry':'雨種・乾燥','rain_humid':'雨種・湿潤','cloud_dry':'雲種・乾燥','cloud_humid':'雲種・湿潤'}[case]
 ax[0].plot(a[:,0]/60,a[:,4],color=color,label=label);ax[0].plot(b[:,0]/60,b[:,4],'--',color=color,alpha=.75)
ax[0].set(xlabel='世界時間（分）',ylabel='地面に到達した水 (kg/m²)',title='① 実行済みのWRF（破線）との同条件比較');ax[0].legend(ncol=2);ax[0].grid(alpha=.2)
for r,c in zip(S['TVD_grid'],['#b91c1c','#64748b','#d97706','#087f8c']):
 label={'rain_dry':'雨・乾燥','rain_humid':'雨・湿潤','cloud_dry':'雲・乾燥','cloud_humid':'雲・湿潤'}[r['case']]
 ax[1].plot(r['grids'],r['donor'],'--o',color=c,label=label+' 旧');ax[1].plot(r['grids'],r['TVD'],'-s',color=c,label=label+' TVD')
ax[1].set(xticks=[40,80,160],xlabel='鉛直格子数',ylabel='30分後の到達水 (kg/m²)',title='② 高次輸送で格子依存が縮小（未採用）');ax[1].legend(ncol=2,fontsize=9);ax[1].grid(alpha=.2)
fig.suptitle('R09 暖かい雲・雨・再蒸発の物理\n固定柱の局所実験／全球気候ではない',fontsize=16,fontweight='bold');fig.savefig('rain-comparison.png',dpi=150);fig.savefig('rain-comparison.svg');plt.close(fig)
fig,ax=plt.subplots(2,1,figsize=(8,7.5),layout='constrained')
r=[z for z in C['rows'] if z['LWC_g_m3']==.3 and z['thickness_m']==300.]
ax[0].plot([z['N_cm3'] for z in r],[z['table_tau'] for z in r],'-o',color='#087f8c',label='RRTMGP表');ax[0].plot([z['N_cm3'] for z in r],[z['geometric_tau'] for z in r],'--s',color='#d97706',label='幾何光学近似');ax[0].set(xlabel='雲粒数 (個/cm³)',ylabel='可視帯の光学的厚さ',title='① 同じ雲水量90g/m²でも粒数で光学特性が変わる');ax[0].legend();ax[0].grid(alpha=.2)
r=[z for z in I['phase_cases'] if z['input_p']==70000 and 'melt_fraction' in z];x=[100*z['melt_fraction'] for z in r]
ax[1].stackplot(x,[z['ice']*1000 for z in r],[z['liquid']*1000 for z in r],labels=['氷','液水'],colors=['#93c5fd','#0f766e']);ax[1].set(xlabel='凝結水中の融解割合 (%)',ylabel='相質量 (g/kg乾燥空気)',title='② 273.15Kの融解潜熱：温度を上げず相が変わる');ax[1].legend();ax[1].grid(alpha=.2)
fig.suptitle('R09 雲の光学特性と氷・液水の相平衡\n雲放射・雪粒子の時間発展は未検証',fontsize=16,fontweight='bold');fig.savefig('cloud-ice-comparison.png',dpi=150);fig.savefig('cloud-ice-comparison.svg');plt.close(fig)
