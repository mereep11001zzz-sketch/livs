import sys,json,pathlib,numpy as np,matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt,font_manager
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':10,'figure.facecolor':'#f7f8fa','axes.facecolor':'#f7f8fa','axes.spines.top':False,'axes.spines.right':False})
out=pathlib.Path(sys.argv[1]);cl=pathlib.Path(sys.argv[2]);regions=json.load(open(sys.argv[3]));r=regions['comparison'];cases=['D','G','U','X','C'];labels=['D 一層基準','G 二層基準','U 上層輸送','X 層間交換','C 凝結配分'];cols=['#87949f','#d68540','#418c87','#9270ac','#506db2'];refs=['OMN','ARE','KWT','QAT','PSX'];rn=['サーヴェル\n（オマーン）','ラデーヴァ\n（UAE）','タルミール\n（クウェート）','カディーム\n（カタール）','テルマリス\n（パレスチナ）'];d=json.load(open('/tmp/livs-w111-climate/D/review.json'));g=json.load(open('/tmp/livs-w112-climate/G/review.json'));js=[d,g]+[json.load(open(cl/c/'review.json')) for c in cases[2:]]
v=np.array([[sum(next(p['mean_precip_mm'] for p in j['new_countries'] if p['reference']==q)) for q in refs] for j in js])
fig=plt.figure(figsize=(13.4,9.2),dpi=150,layout='constrained');gs=fig.add_gridspec(2,2,height_ratios=[1.55,1]);a=fig.add_subplot(gs[0,:]);x=np.arange(5)
for i,c in enumerate(cases):
 b=a.bar(x+(i-2)*.155,v[i],.155,color=cols[i],label=labels[i]);a.bar_label(b,fmt='%.0f',padding=2,fontsize=8)
a.set_xticks(x,rn);a.set_ylim(0,v.max()*1.22);a.grid(axis='y',alpha=.18);a.set_axisbelow(True);a.set_title('新5国｜同じ地形・下層条件で各処理を単独変更',loc='left',weight='bold');a.set_ylabel('mm / モデル年');a.legend(ncol=5,loc='upper right',frameon=False,fontsize=9)
b=fig.add_subplot(gs[1,0]);x=np.arange(5);p=[q['new_region_pass'] for q in js];p2=[q['new_contrast_pass'] for q in js];local={q['case']:q['frozen_local_30']['split_results']['all']['passed'] for q in r}
for i,(vals,n,col) in enumerate([(p,'旧17基準','#397b78'),(p2,'旧5対照','#8ca4ba'),([local[c] for c in cases],'新30詳細','#c19a63')]):
 bars=b.bar(x+(i-1)*.23,vals,.23,color=col,label=n);b.bar_label(bars,padding=2)
b.set_xticks(x,cases);b.set_ylim(0,33);b.set_title('固定地域判定の合格数',loc='left',weight='bold');b.legend(ncol=3,loc='upper right',frameon=False,fontsize=9);b.grid(axis='y',alpha=.18);b.set_axisbelow(True)
c=fig.add_subplot(gs[1,1]);w=v[2:]-v[1];m=max(1,abs(w).max());from matplotlib.colors import TwoSlopeNorm
im=c.imshow(w,aspect='auto',cmap='RdBu_r',norm=TwoSlopeNorm(vmin=-m,vcenter=0,vmax=m))
for i in range(3):
 for j in range(5):c.text(j,i,f'{w[i,j]:+.0f}',ha='center',va='center',color='white' if abs(w[i,j])>.55*m else '#172033')
c.set_xticks(range(5),refs);c.set_yticks(range(3),['U−G 上層輸送','X−G 層間交換','C−G 凝結配分']);c.set_title('G（旧二層）との差（mm / モデル年）',loc='left',weight='bold');fig.colorbar(im,ax=c,shrink=.8,pad=.02);fig.suptitle('LIVS WORLD113｜二層大気の処理を個別に切り分ける\n設計モデル内の値・現実暦年ではない / 177国・397拠点維持 / 正式採用前',fontsize=16,weight='bold');fig.savefig(out/'LIVS-WORLD113-cause-comparison.png',bbox_inches='tight')
