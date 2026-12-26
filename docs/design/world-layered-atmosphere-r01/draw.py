import json,sys,numpy as np,matplotlib,pathlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt,font_manager
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'figure.facecolor':'#f7f8fa','axes.facecolor':'#f7f8fa'})
o=pathlib.Path(sys.argv[1]);a=json.load(open(o/'comparison.json'))['cases'];j=json.load(open(sys.argv[2])); names=['L 基準','D 山地追加','G 二層大気','GL 局地接続'];col=['#94a3b8','#438b8b','#e0a04b','#4e6fae'];ref=['OMN','ARE','KWT','QAT','PSX'];rn=['サーヴェル\n（オマーン）','ラデーヴァ\n（UAE）','タルミール\n（クウェート）','カディーム\n（カタール）','テルマリス\n（パレスチナ）']
fig=plt.figure(figsize=(13,9),dpi=150,layout='constrained');g=fig.add_gridspec(2,2,height_ratios=[1.7,1]);ax=fig.add_subplot(g[0,:]);x=np.arange(5);p=[]
for i,v in enumerate(a):
 Y=[next(q['P_model_year'] for q in v['new5'] if q['reference']==r) for r in ref];p.append(Y);b=ax.bar(x+(i-1.5)*.19,Y,.19,color=col[i],label=names[i]);ax.bar_label(b,fmt='%.0f',fontsize=9,padding=2)
ax.set_xticks(x,rn);ax.set_ylabel('mm / モデル年');ax.set_title('新5国｜年降水を同条件で比較',loc='left',weight='bold');ax.legend(frameon=False,ncol=4,loc='upper right');ax.set_ylim(0,max(np.ravel(p))*1.18);ax.set_axisbelow(True);ax.grid(axis='y',alpha=.19)
# Find region evaluation structure (same W111 verifier schema).
detail={v['case']:v['frozen_local_30']['split_results']['all']['passed'] for v in j['comparison']}
b=fig.add_subplot(g[1,0]);x=np.arange(4);forbars=[[v['pass17'] for v in a],[v['pass5'] for v in a],[detail[v['case']] for v in a]]
for i,(v,c,n) in enumerate(zip(forbars,['#397b78','#8ca4ba','#c19a63'],['旧17基準','旧5対照','新30詳細'])):
 k=b.bar(x+(i-1)*.23,v,.23,color=c,label=n);b.bar_label(k,padding=2)
b.set_xticks(x,names);b.set_ylim(0,33);b.set_title('固定条件の合格数',loc='left',weight='bold');b.legend(frameon=False,ncol=3,fontsize=8);b.set_axisbelow(True);b.grid(axis='y',alpha=.18)
c=fig.add_subplot(g[1,1]);p=np.array(p);v=np.stack([p[1]-p[0],p[2]-p[1],p[3]-p[2]]);m=max(1,abs(v).max());from matplotlib.colors import TwoSlopeNorm
im=c.imshow(v,aspect='auto',cmap='RdBu_r',norm=TwoSlopeNorm(vmin=-m,vcenter=0,vmax=m))
for i in range(3):
 for k in range(5):c.text(k,i,f'{v[i,k]:+.0f}',ha='center',va='center',color='white' if abs(v[i,k])>.55*m else '#172033')
c.set_xticks(range(5),ref);c.set_yticks(range(3),['D−L 地形','G−D 二層化','GL−G 局地結合']);c.set_title('段階別効果（mm / モデル年）',loc='left',weight='bold');fig.colorbar(im,ax=c,shrink=.8,pad=.02)
fig.suptitle('LIVS WORLD112｜全球二層大気と局地地形・海風の実計算\n設計モデル値・現実観測値ではない / 177国・397拠点維持 / 正式採用前',fontsize=16,weight='bold');fig.savefig(o/'LIVS-WORLD112-climate-comparison.png',bbox_inches='tight')
