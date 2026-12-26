import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt,font_manager
import numpy as np,json,pathlib
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':12,'figure.facecolor':'#f8f9fa'})
root=pathlib.Path(__file__).resolve().parents[1]; dirs=['w118-sphere-flux','w119-sphere','w119-sphere-face']; labs=['W118 分離流束','W119 A 軸角運動量','W119 B 面再構成']; colors=['#777d87','#c27b42','#286d91']
j=[json.load(open(root/p/'sphere-review.json')) for p in dirs]
fig,ax=plt.subplots(2,2,figsize=(13,8.4),dpi=150,layout='constrained')
for t,l,c in zip(j,labs,colors):
 w=t['results']['rotating_jet'];x=[x['cells'] for x in w]
 ax[0,0].plot(x,[x['velocity_rms_error_m_s'] for x in w],marker='o',label=l,color=c)
 ax[0,1].plot(x,[x['pressure_rms_error_Pa'] for x in w],marker='o',label=l,color=c)
 ax[1,0].loglog(x,[max(abs(x['absolute_axial_angular_momentum_rel_change'])*100,1e-14) for x in w],marker='o',label=l,color=c)
for a in ax.flat[:3]:
 a.set_xscale('log');a.set_xticks([320,1280,5120],['320','1,280','5,120']);a.set_xlabel('球面セル数');a.grid(alpha=.25);a.legend(fontsize=9)
ax[0,0].set(title='6時間の風速誤差',ylabel='RMS誤差 m/s');ax[0,0].axhline(1,color='#333',ls='--',lw=1)
ax[0,1].set(title='6時間の気圧誤差',ylabel='RMS誤差 Pa')
ax[1,0].set(title='絶対軸角運動量｜桁違いに改善',ylabel='変化の絶対値 %');ax[1,0].axhline(.1,color='#333',ls='--',lw=1);ax[1,0].text(500,1.3e-13,'丸め誤差域（下限 $10^{-14}$%）',fontsize=10)
vals=[.650765,.015959];ax[1,1].bar(['A：セル中心','B：面再構成'],vals,color=colors[1:],width=.55);ax[1,1].set(title='独立QA｜等温自由エネルギーの増加',ylabel='相対増加 %（1280セル・6時間）');ax[1,1].set_ylim(0,.75)
for i,v in enumerate(vals):ax[1,1].text(i,v+.018,f'{v:.4f}%',ha='center')
ax[1,1].text(.52,.79,'増加は未解決。\n総エネルギー合格ではない',transform=ax[1,1].transAxes,fontsize=10,va='top',ha='left')
fig.suptitle('WORLD119｜球面の運動量を保存する新計算法\n水平 20/20・鉛直熱力学 18/18（独立）／大気全体の結合は別検証',fontsize=17,weight='bold')
fig.savefig(root/'w119-root/LIVS-WORLD119-dynamics.png',bbox_inches='tight')
