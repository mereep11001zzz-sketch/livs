import json,pathlib,sys,numpy as np,matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt,font_manager
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':10,'figure.facecolor':'#f7f8fa','axes.facecolor':'#f7f8fa','axes.spines.top':False,'axes.spines.right':False})
out=pathlib.Path(sys.argv[1]);ref=json.load(open(sys.argv[2]));by={r['id']:r for r in ref};ids=['ARE','QAT','KWT','OMN','PSX','OMN-DHOFAR'];names=['アブダビ\n(UAE)','ドーハ\n(カタール)','クウェート市\n(クウェート)','マスカット\n(オマーン)','バッティール\n(パレスチナ)','サラーラ\n(オマーン南部)'];seasons=['MAM','JJA','SON','DJF'];ss=['3〜5月','6〜8月','9〜11月','12〜2月'];c=['#519b7b','#e69b39','#986fbd','#627da8'];p=np.array([[by[k]['seasonal'][q]['precip_total_mm'] for q in seasons] for k in ids]); T=np.array([[by[k]['seasonal'][q]['T2M'] for q in seasons] for k in ids]);rh=np.array([[by[k]['seasonal'][q]['RH2M'] for q in seasons] for k in ids]);fig=plt.figure(figsize=(12.4,8.4),dpi=150,layout='constrained');g=fig.add_gridspec(2,2,height_ratios=[1.3,1]);a=fig.add_subplot(g[0,:]);x=np.arange(6);bot=np.zeros(6)
for k,q in enumerate(ss):
 bars=a.bar(x,p[:,k],bottom=bot,color=c[k],label=q,width=.68)
 for i,v in enumerate(p[:,k]):
  if v>=27:a.text(i,bot[i]+v*.5,f'{v:.0f}',ha='center',va='center',color='white',fontsize=9)
 bot+=p[:,k]
a.bar_label(bars,labels=[f'{v:.0f} mm' for v in bot],padding=4,fontsize=10);a.set_xticks(x,names);a.set_ylabel('地球の年降水量（mm）');a.set_ylim(0,max(bot)*1.22);a.legend(ncol=4,loc='upper left',frameon=False);a.set_title('NASA POWER実取得 2001〜2020年平年値｜各参考地点の年降水・季節構成',loc='left',weight='bold');a.grid(axis='y',alpha=.17);a.set_axisbelow(True)
for k,(arr,label,cmap) in enumerate([(T,'季節平均気温（℃）','YlOrRd'),(rh,'季節平均相対湿度（%）','YlGnBu')]):
 ax=fig.add_subplot(g[1,k]);im=ax.imshow(arr,aspect='auto',cmap=cmap);ax.set_xticks(range(4),ss);ax.set_yticks(range(6),[j.split('\n')[0] for j in names]);ax.set_title(label,loc='left',weight='bold')
 for i in range(6):
  for j in range(4):ax.text(j,i,f'{arr[i,j]:.1f}',ha='center',va='center',color='white' if arr[i,j]>arr.min()+.7*(arr.max()-arr.min()) else '#172033',fontsize=9)
 fig.colorbar(im,ax=ax,shrink=.78,pad=.025)
fig.suptitle('LIVS WORLD113｜地球上の参考気候を取得・照合する\n実在の地点・NASAの再解析平年値 / 架空国平均やLIVS年間雨量ではない',fontsize=15,weight='bold');fig.savefig(out/'LIVS-WORLD113-real-climate-reference.png',bbox_inches='tight')
