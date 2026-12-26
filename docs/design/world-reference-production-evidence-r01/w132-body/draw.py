import csv,json, numpy as np, matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt,font_manager as fm
from pathlib import Path
P=Path(__file__).resolve().parent
font=fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']=font.get_name()
plt.rcParams['axes.unicode_minus']=False
plt.rcParams['font.size']=11
data=np.genfromtxt(P/'cross-sections.csv',dtype=None,delimiter=',',names=True,encoding='utf8')
sc=np.genfromtxt(P/'scalar-comparison.csv',delimiter=',',names=True)
r=json.load(open(P/'results.json'))
fig,axs=plt.subplots(2,2,figsize=(13,9),layout=None)
fig.suptitle('WORLD132｜G2a P0 骨盤〜大腿の段差を実数値で分離',fontsize=19,fontproperties=font)
for label,col in [('K','#bc6b45'),('M','#275f83')]:
 d=data[data['candidate']==label]; z=d['height_mm']
 ax=axs[0,0];ax.plot(d['right_extent_mm'],z,label=label,c=col,lw=2);ax.plot(d['left_extent_mm'],z,c=col,lw=2)
 ax=axs[0,1];ax.plot(z,d['width_mm'],label=label,c=col,lw=2)
 q=r['metrics'][label];ax.scatter(q['min_z_mm'],q['within_pelvis_lower_half_min_width_mm'],c=col,s=35)
 ax.annotate(f"{label}: {q['max_minus_min_mm']:.2f}mmの幅差",(q['min_z_mm'],q['within_pelvis_lower_half_min_width_mm']),xytext=(q['min_z_mm']+7, q['within_pelvis_lower_half_min_width_mm']-8 if label=='K' else q['within_pelvis_lower_half_min_width_mm']-18),color=col, fontsize=10)
 ax=axs[1,0];ax.plot(z,d['area_m2']*1e4,label=label+'実断面',c=col,alpha=.6,lw=2)
for ax in axs.flat:ax.grid(alpha=.22)
for h in [950,1015,1080]:
 axs[0,0].axhline(h,ls=':',c='gray')
 for i in [(0,1),(1,0),(1,1)]:axs[i].axvline(h,ls=':',c='gray')
axs[0,0].set(title='実メッシュ外縁の投影包絡（脚間の形は省略）',xlabel='左右位置 [mm]',ylabel='足底からの高さ [mm]',xlim=(-205,205),ylim=(850,1110),aspect='equal')
axs[0,1].set(title='同じ高さでの全幅：分岐下半分の絞り',xlabel='高さ [mm]',ylabel='左右全幅 [mm]',xlim=(935,1035),ylim=(310,390))
zz=sc['height_m']*1000
axs[1,0].plot(zz,sc['scalar_candidate_m2']*1e4,ls='--',c='#36936c',label='体積保存のスカラー候補',lw=2)
axs[1,0].scatter([950,1015,1080],np.array(r['scalar']['anchor_area_m2'])*1e4,c='black',s=30,label='固定断面積')
axs[1,0].set(title='水平断面積：固定値・積分を保持',xlabel='高さ [mm]',ylabel='面積 [cm²]',xlim=(935,1095))
axs[1,1].plot(zz,np.gradient(sc['piecewise_linear_m2'],sc['height_m']),color='#777',label='旧面積線形')
axs[1,1].plot(zz,np.gradient(sc['scalar_candidate_m2'],sc['height_m']),color='#36936c',label='スカラー候補',lw=2)
axs[1,1].set(title='面積変化率：微分の飛びを抑える',xlabel='高さ [mm]',ylabel='dA/dz [m²/m]',xlim=(935,1095))
for ax in axs.flat:
 ax.legend(prop=font,loc='best')
 for t in [ax.title,ax.xaxis.label,ax.yaxis.label]:t.set_fontproperties(font)
fig.subplots_adjust(left=.075,right=.98,top=.89,bottom=.12,hspace=.34,wspace=.26)
fig.text(.5,.035,'K/M ともに過去の独立目視不合格。緑は断面積だけの数学試験であり、人体外観・輪郭・組織・接触は未検証。',ha='center',fontproperties=font,fontsize=11)
fig.savefig(P/'LIVS-WORLD132-body-profile.png',dpi=150,bbox_inches='tight')
