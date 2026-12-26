import json,pathlib,sys,numpy as np,matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt,font_manager
from matplotlib.colors import TwoSlopeNorm
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':10,'figure.facecolor':'#f7f8fa','axes.facecolor':'#f7f8fa','axes.spines.top':False,'axes.spines.right':False})
p=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);ec=pathlib.Path(sys.argv[3]);cl=json.load(open(p/'comparison/review.json'));cases=['D','G','U','E','H','EH'];reg=['OMN','ARE','KWT','QAT','PSX'];labels=['サーヴェル\n（オマーン）','ラデーヴァ\n（UAE）','タルミール\n（クウェート）','カディーム\n（カタール）','テルマリス\n（パレスチナ）']
cols=['#8a96a4','#ad7b45','#7ea4aa','#6a8ec1','#c57d9b','#388c75']
q=cl['cases'];v=np.array([[q[k]['countries'][r]for r in reg]for k in cases])
fig=plt.figure(figsize=(14,9.7),dpi=145,layout='constrained')
gs=fig.add_gridspec(2,2,height_ratios=[1.35,1]);a=fig.add_subplot(gs[0,:]);x=np.arange(5)
for i,k in enumerate(cases):
 b=a.bar(x+(i-2.5)*.136,v[i],.136,color=cols[i],label=k);a.bar_label(b,fmt='%.0f',padding=2,fontsize=7.5)
a.set_xticks(x,labels);a.set_ylim(0,v.max()*1.2);a.set_ylabel('mm / モデル年');a.set_title('新5国｜年間降水の比較（現実の年降水量とは別）',loc='left',weight='bold');a.legend(ncol=6,loc='upper right',frameon=False);a.grid(axis='y',alpha=.18)
b=fig.add_subplot(gs[1,0]);x=np.arange(len(cases));pc=[q[k]['old17_pass']for k in cases];p2=[q[k]['old5_pass']for k in cases]
local=None
if ec.exists():
 j=json.load(open(ec));rr=j.get('comparison',[])
 if isinstance(rr,list):
  local={r['case']:r['frozen_local_30']['split_results']['all']['passed'] for r in rr if 'case' in r and 'frozen_local_30' in r}
eco=json.load(open(ec.parent/'ecology-comparison.json'))['cases'];series=[(pc,'旧17基準','#397b78'),(p2,'旧5対照','#8ca4ba'),([local[k] for k in cases],'新30詳細','#c19a63'),([eco[k]['old_17_threshold_count']for k in cases],'生態17','#9a719e')]
for i,(vals,name,color) in enumerate(series):
 bars=b.bar(x+(i-1.5)*.18,vals,.18,color=color,label=name);b.bar_label(bars,padding=2,fontsize=8)
b.set_xticks(x,cases);b.set_ylim(0,33);b.set_title('判定基準は変えていない',loc='left',weight='bold');b.legend(ncol=2,frameon=False);b.grid(axis='y',alpha=.18)
c=fig.add_subplot(gs[1,1]);w=np.array([[cl['country_factorial_effects'][r][k]for r in reg]for k in ['terrain_E_minus_G','upper_H_minus_G','combined_EH_minus_G','interaction_EH_minus_E_minus_H_plus_G']]);m=max(1,np.abs(w).max());im=c.imshow(w,aspect='auto',cmap='RdBu_r',norm=TwoSlopeNorm(vmin=-m,vcenter=0,vmax=m))
for i in range(4):
 for j in range(5):c.text(j,i,f'{w[i,j]:+.0f}',ha='center',va='center',color='white'if abs(w[i,j])>.54*m else '#172033')
c.set_xticks(range(5),reg);c.set_yticks(range(4),['E−G 地形だけ','H−G 上空風だけ','EH−G 統合','交互作用']);c.set_title('G（旧二層）からの効果 (mm/モデル年)',loc='left',weight='bold');fig.colorbar(im,ax=c,shrink=.83)
fig.suptitle('LIVS WORLD115｜地形・上空風の独立効果と統合結果\nD：一層｜G：二層｜U：上層=下層｜E：地形｜H：校正上層｜EH：統合／正式採用前',fontsize=16,weight='bold');fig.savefig(out/'LIVS-WORLD115-factorial-comparison.png',bbox_inches='tight');plt.close(fig)
z=np.load(p/'comparison/climate-comparison.npz');ap={str(k):v for k,v in zip(z['case'],z['global_annual_precip_float32'])}
lf=np.load('/tmp/livs-w112-climate/G/climate-candidate.npz')['land_fraction'];fig,ax=plt.subplots(2,2,figsize=(14,8.3),dpi=150,layout='constrained');delta=[ap[k]-ap['G']for k in ['E','H','EH']];lim=max(50,float(np.percentile(np.abs(np.stack(delta))[:,lf>.5],98))); 
def base(a):
 a.set_xlim(-180,180);a.set_ylim(-1,1);a.set_xticks([-180,-90,0,90,180]);a.set_yticks(np.sin(np.radians([-60,-30,0,30,60])),['60°S','30°S','0°','30°N','60°N']);a.contour(np.linspace(-179.7,179.7,600),np.linspace(.99667,-.99667,300),lf,[.5],colors='#2c3e50',linewidths=.33);a.set_aspect('auto')
a=ax[0,0];im=a.imshow(np.ma.masked_where(lf<.5,ap['G']),extent=(-180,180,-1,1),origin='upper',cmap='YlGnBu',vmin=0,vmax=np.percentile(ap['G'][lf>.5],98));base(a);a.set_title('G｜旧二層の年間降水');fig.colorbar(im,ax=a,shrink=.8,label='mm / モデル年')
for a,k,w in zip(ax.flat[1:],['E−G 地形','H−G 上空循環','EH−G 統合'],delta):
 im=a.imshow(np.ma.masked_where(lf<.5,w),extent=(-180,180,-1,1),origin='upper',cmap='RdBu',norm=TwoSlopeNorm(vmin=-lim,vcenter=0,vmax=lim));base(a);a.set_title(k+'｜年間降水差')
fig.colorbar(im,ax=list(ax.flat[1:]),shrink=.7,label='差 mm / モデル年（98%範囲で色表示）');fig.suptitle('LIVS WORLD115｜全世界降水分布の変化（同じ陸海・海洋条件）\n青＝増加、赤＝減少／設計計算値、正式採用前',fontsize=16,weight='bold');fig.savefig(out/'LIVS-WORLD115-global-precipitation.png',bbox_inches='tight')
