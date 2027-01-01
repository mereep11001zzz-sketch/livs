import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':12,'axes.unicode_minus':False,'figure.facecolor':'#f9fafb','axes.facecolor':'#fff','axes.spines.top':False,'axes.spines.right':False})
D=json.load(open('dynamics-results.json')); S=json.load(open('sphere-results.json'));R=json.load(open('radiation-results.json'));V=json.load(open('vertical-results.json'))
colors={'r06':'#d97706','hllc':'#64748b','muscl':'#087f8c'}
fig,ax=plt.subplots(2,1,figsize=(8,8),layout='constrained')
for name in colors:
 a=[x for x in D if x['case']=='wave' and x['method']==name and x['radius_m']==1250000][:4];ax[0].plot([x['n'] for x in a],[100*x['wave_pressure_l2'] for x in a],'-o',color=colors[name],label={'r06':'R06','hllc':'HLLC 1次','muscl':'MUSCL-HLLC 2次'}[name])
ax[0].set(xscale='log',yscale='log',xticks=[20,40,80,160],xticklabels=[20,40,80,160],xlabel='格子数',ylabel='圧力波の相対誤差 (%)',title='① 圧力波：LIVS半径、1/4周期');ax[0].legend();ax[0].grid(alpha=.2,which='both')
for order,c in [(2,'#d97706'),(4,'#087f8c')]:
 a=[x for x in S if x['case']=='steady' and x['order']==order][:5];ax[1].plot([x['n'] for x in a],[x['height_max_abs_m'] for x in a],'-o',color=c,label=f'{order}次差分')
ax[1].set(xscale='log',yscale='log',xticks=[16,32,64,128,256],xticklabels=[16,32,64,128,256],xlabel='緯度格子数',ylabel='最大水面高さ誤差 (m)',title='② 地球の解析解：SWTC2 軸対称・5日後');ax[1].legend();ax[1].grid(alpha=.2,which='both')
for a0 in ax: a0.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
fig.suptitle('大気力学の独立検証 R07\n実ゲームの全球モデルではない',fontweight='bold',fontsize=16);fig.savefig('dynamics-comparison.png',dpi=160);plt.close(fig)
fig,ax=plt.subplots(2,1,figsize=(8,8),layout='constrained')
keys=['grey-3-original','band-3-original','band-60-original','RTE-RRTMGP-reference'];label=['R06 灰色3層','R06 2帯域3層','2帯域60層','外部 RRTMGP']
a=np.array([R['lbl_global_mean']['comparisons'][k]['PD_error'] for k in keys]);x=np.arange(len(keys));width=.35
ax[0].bar(x-width/2,a[:,0],width,color='#306fa3',label='宇宙へ出る長波');ax[0].bar(x+width/2,a[:,1],width,color='#d97706',label='地表へ戻る長波');ax[0].axhline(0,color='#475569',linewidth=.8);ax[0].set(xticks=x,xticklabels=label,ylabel='LBLRTMとの差 (W/m²)',title='① 現代地球100地点の加重平均');ax[0].legend();ax[0].grid(axis='y',alpha=.2)
match=['grey-3-original','band-3-original','band-60-original']
b=np.array([[R['comparisons'][k]['Present day (PD)'][f]['rmse'] for f in ('olr','surface_down')] for k in match]);xx=np.arange(len(match))
ax[1].bar(xx-width/2,b[:,0],width,color='#306fa3');ax[1].bar(xx+width/2,b[:,1],width,color='#d97706');ax[1].set(xticks=xx,xticklabels=label[:3],ylabel='RRTMGP地点別RMSE (W/m²)',title='② 地点別誤差：層数だけでは解消しない');ax[1].grid(axis='y',alpha=.2)
fig.suptitle('独立した放射モデルとの比較\n地球・晴天・長波／LIVSの気候採用ではない',fontweight='bold',fontsize=16);fig.savefig('radiation-comparison.png',dpi=160);plt.close(fig)
fig,ax=plt.subplots(figsize=(8,5.7),layout='constrained')
v=[z for z in V if z['surface_temp_K']==288.];x=np.arange(len(v));w=.19
for j in range(2):
 ax.bar(x+(j*2-1.5)*w,[z['analytic_adjacent_difference_Jkg'][j]/1000 for z in v],w,label=f'解析解 {["下→中","中→上"][j]}',color=['#0c7891','#4ca6b8'][j])
 ax.bar(x+(j*2-.5)*w,[z['r06_adjacent_difference_Jkg'][j]/1000 for z in v],w,label=f'R06 {["下→中","中→上"][j]}',color=['#bd6b08','#edaa51'][j])
ax.axhline(0,color='#333');ax.set(xticks=x,xticklabels=['等温','安定 0.8倍','中立 1.0倍','不安定 1.2倍'],ylabel='下層−上層の静的エネルギー (kJ/kg)',title='鉛直安定性：正なら不安定\n地表288Kの乾燥解析プロファイル')
ax.legend(ncol=2,fontsize=10);ax.grid(axis='y',alpha=.2);fig.savefig('vertical-comparison.png',dpi=160);plt.close(fig)
