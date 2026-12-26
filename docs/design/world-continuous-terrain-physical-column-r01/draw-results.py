import matplotlib
matplotlib.use('Agg')
import numpy as np, json,pathlib,sys
from matplotlib import pyplot as plt,font_manager
from matplotlib.colors import TwoSlopeNorm
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':10,'figure.facecolor':'#f7f8fa','axes.facecolor':'#f7f8fa','axes.spines.top':False,'axes.spines.right':False})
root=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);report=json.load(open(root/'comparison/review.json'))['cases']
z=np.load(root/'comparison/comparison-climate.npz');A={str(k):v for k,v in zip(z['case'],z['annual_raw_float32'])};lf=np.load(root/'P/climate-candidate.npz')['land_fraction']
fig,axs=plt.subplots(2,2,figsize=(14,8.8),dpi=145,layout='constrained')
def axes(a):
 a.set_xlim(-180,180);a.set_ylim(-1,1);a.set_xticks([-180,-90,0,90,180]);a.set_yticks(np.sin(np.radians([-60,-30,0,30,60])),['60°S','30°S','0°','30°N','60°N']);a.contour(np.linspace(-179.7,179.7,600),np.linspace(.99667,-.99667,300),lf,[.5],colors='#34485c',linewidths=.38);a.set_aspect('auto')
def map0(a,q,title,unit,vmax):
 im=a.imshow(np.ma.masked_where(lf<.5,q),extent=(-180,180,-1,1),origin='upper',cmap='YlGnBu',vmin=0,vmax=vmax);axes(a);a.set_title(title);fig.colorbar(im,ax=a,shrink=.72,label=unit)
def diff(a,q,title,unit):
 lim=max(1,float(np.percentile(np.abs(q[lf>.5]),98)));im=a.imshow(np.ma.masked_where(lf<.5,q),extent=(-180,180,-1,1),origin='upper',cmap='RdBu',norm=TwoSlopeNorm(vmin=-lim,vcenter=0,vmax=lim));axes(a);a.set_title(title);fig.colorbar(im,ax=a,shrink=.72,label=unit)
map0(axs[0,0],A['G'],'G｜旧二層・年間降水','mm / 旧設計年',np.percentile(A['G'][lf>.5],98))
diff(axs[0,1],A['F']-A['G'],'F−G｜連続地形による差','差 mm / 旧設計年')
map0(axs[1,0],A['P'],'P｜物理水柱・56日間の降水','mm / 56日',np.percentile(A['P'][lf>.5],98))
diff(axs[1,1],A['PF']-A['P'],'PF−P｜同じ物理水柱で地形だけ変更','差 mm / 56日')
fig.suptitle('LIVS WORLD116｜地形・物理水柱の全球計算\n上段と下段は時間・式が異なるため絶対量を直接比較しない／青＝増加、赤＝減少',fontsize=16,weight='bold')
fig.savefig(out/'LIVS-WORLD116-global-climate.png',bbox_inches='tight');plt.close(fig)
fig,ax=plt.subplots(2,2,figsize=(13,9),dpi=145,layout='constrained');r=['OMN','ARE','KWT','QAT','PSX'];names=['オマーン','UAE','クウェート','カタール','パレスチナ'];x=np.arange(5)
for i,(a,cs,title,unit)in enumerate([(ax[0,0],['G','F'],'旧計算：同じ式・地形だけ変更','mm / 旧設計年'),(ax[0,1],['P','PF'],'物理水柱：同じ56日・地形だけ変更','mm / 56日')]):
 for j,k in enumerate(cs):
  vals=[report[k]['country_mean_P_raw'][n]for n in r];bars=a.bar(x+(j-.5)*.34,vals,.34,label=k,color=['#8399aa','#368b78'][j]);a.bar_label(bars,fmt='%.0f',padding=2,fontsize=8)
 a.set_xticks(x,names);a.set_ylabel(unit);a.set_title(title,loc='left',weight='bold');a.legend(frameon=False);a.grid(axis='y',alpha=.18);a.set_ylim(0,max(a.get_ylim()[1],1)*1.13)
a=ax[1,0]
for i,k in enumerate(['P','PF']):
 q=report[k]['dry_air_continuity_diagnostic'];p95=[100*v['prescribed_air_mass_continuity_relative_abs_p50_p95_p99_max'][1]for v in q];bars=a.bar(np.arange(4)+(i-.5)*.32,p95,.32,label=k,color=['#6a8ec1','#c07a78'][i]);a.bar_label(bars,fmt='%.0f',padding=2,fontsize=8)
a.set_xticks(range(4),['春','夏','秋','冬']);a.set_ylabel('セルの柱空気質量の相対差 p95 (%)');a.set_title('未解決：指定風の空気質量連続性',loc='left',weight='bold');a.legend(frameon=False);a.grid(axis='y',alpha=.18)
a=ax[1,1];keys=['G','F','P','PF'];xp=np.arange(4);a.bar(xp-.17,[report[k]['old17_pass_raw']for k in keys],.34,label='旧17条件',color='#437d78');a.bar(xp+.17,[report[k]['old5_pass_raw']for k in keys],.34,label='旧5対照',color='#9caec4')
for bars in a.containers:a.bar_label(bars,padding=2)
a.set_xticks(xp,keys);a.set_ylim(0,19);a.axvline(1.5,color='#666',ls='--',lw=1);a.text(.5,18,'旧基準',ha='center',fontsize=10);a.text(2.5,18,'物理56日の参考照合',ha='center',fontsize=10);a.set_title('旧判定は保持・物理側は合格判定ではない',loc='left',weight='bold');a.legend(frameon=False,loc='upper right',bbox_to_anchor=(1,.88));a.grid(axis='y',alpha=.18)
fig.suptitle('WORLD116｜独立比較と統合効果：時間尺度を分離\n水分保存の検査と、気候・空気の運動の成立は別',fontsize=16,weight='bold')
fig.savefig(out/'LIVS-WORLD116-result-comparison.png',bbox_inches='tight')
