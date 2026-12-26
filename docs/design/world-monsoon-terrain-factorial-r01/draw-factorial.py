import json,sys,pathlib,numpy as np,matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt,font_manager
from matplotlib.colors import TwoSlopeNorm
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'figure.facecolor':'#f7f8fa','axes.facecolor':'#f7f8fa'})
out=pathlib.Path(sys.argv[1]);r=json.load(open(out/'factorial-comparison.json')); a=r['cases']; names=['L 基準','W 季節風','D 地形','DW 両方']; colors=['#94a3b8','#e79741','#458a8a','#4e6fae']; refs=['OMN','ARE','KWT','QAT','PSX']; rnames=['サーヴェル\n（オマーン）','ラデーヴァ\n（UAE）','タルミール\n（クウェート）','カディーム\n（カタール）','テルマリス\n（パレスチナ）']
fig=plt.figure(figsize=(13.5,9.4),dpi=150,layout='constrained');gs=fig.add_gridspec(3,2,height_ratios=[1,1,.95])
ax=fig.add_subplot(gs[:2,:]); x=np.arange(5); width=.185
for i,(v,n,c) in enumerate(zip(a,names,colors)):
 p=[next(q['mean_P_mm_model_year'] for q in v['new5'] if q['reference']==ref) for ref in refs]
 bars=ax.bar(x+(i-1.5)*width,p,width,color=c,label=n)
 ax.bar_label(bars,fmt='%.0f',fontsize=8,padding=3)
ax.set_xticks(x,rnames); ax.set_ylabel('年降水柱値（mm / モデル年）');ax.set_title('同じ世界条件における新5国の降水',loc='left',weight='bold');ax.legend(ncol=4,loc='upper right',frameon=False);ax.grid(axis='y',alpha=.18);ax.set_axisbelow(True);ax.set_ylim(0,max(q['mean_P_mm_model_year'] for v in a for q in v['new5'])*1.19)
b=fig.add_subplot(gs[2,0]); x=np.arange(4); detail=json.load(open(sys.argv[2]))['comparison']; local=[q['frozen_local_30']['split_results']['all']['passed'] for q in detail];b.bar(x-.23,[v['old17_pass'] for v in a],.23,color='#397b78',label='旧17基準');b.bar(x,[v['five_contrasts_pass'] for v in a],.23,color='#8ca4ba',label='旧5対照');b.bar(x+.23,local,.23,color='#c19a63',label='新30詳細')
for container in b.containers:b.bar_label(container,padding=2)
b.set_xticks(x,names);b.set_ylim(0,27);b.set_title('地域判定：合格数',loc='left',weight='bold');b.legend(frameon=False,loc='upper right',fontsize=8,ncol=3);b.grid(axis='y',alpha=.18);b.set_axisbelow(True)
c=fig.add_subplot(gs[2,1]);va=np.array([[q[k] for k in ['wind_delta','terrain_delta','interaction_mm']] for q in r['factorial']]).T
m=max(abs(va).max(),1);im=c.imshow(va,aspect='auto',cmap='RdBu_r',norm=TwoSlopeNorm(vmin=-m,vcenter=0,vmax=m))
for i in range(va.shape[0]):
 for j in range(va.shape[1]):c.text(j,i,f'{va[i,j]:+.0f}',ha='center',va='center',color='white' if abs(va[i,j])>.55*m else '#172033',fontsize=10)
c.set_xticks(range(5),refs);c.set_yticks(range(3),['季節風の効果','地形の効果','相互作用']);c.set_title('効果の切り分け（mm / モデル年）',loc='left',weight='bold');fig.colorbar(im,ax=c,shrink=.75,pad=.02)
fig.suptitle('LIVS WORLD111｜南沿岸地形 × 季節風　4条件の実計算比較\n設計モデル値・現実の観測値ではない / 177国・397拠点維持 / 正式採用前',fontsize=16,weight='bold')
fig.savefig(out/'LIVS-WORLD111-factorial-comparison.png',bbox_inches='tight',pad_inches=.20)
