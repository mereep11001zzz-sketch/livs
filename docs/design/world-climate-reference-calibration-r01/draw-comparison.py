import json,pathlib,sys,numpy as np,matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt,font_manager
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.facecolor':'#f7f8fa','axes.facecolor':'#f7f8fa'})
o=pathlib.Path(sys.argv[1]);r=json.load(open(o/'reference-model-comparison.json'));sites={v['id']:v for v in r['sites']};rows={(v['case'],v['id']):v for v in r['results']};ids=['ARE','QAT','KWT','PSX','OMN-DHOFAR','C1-S'];labels=['アブダビ参考（UAE）','ドーハ参考（カタール）','クウェート市参考','バッティール参考（パレスチナ）','サラーラ参考（ドファール）','南アジア参考 C1-S'];cases=['D','G','U','X','C'];cl=['#758293','#df9243','#387f7d','#7f65ad','#4e6fae'];fig,ax=plt.subplots(2,3,figsize=(14,8.4),dpi=150,layout='constrained')
for p,id,label in zip(ax.ravel(),ids,labels):
 s=sites[id];y=np.array(s['reference_P_earth_mm']);dims=['MAM','JJA','SON','DJF'];x=np.arange(4);p.plot(x,y/y.sum()*100,'-o',color='#161c22',linewidth=3.1,label='NASA POWER')
 for k,c in zip(cases,cl):
  v=rows[(k,id)]
  if v['point_usable']:
   a=np.array(v['point_P_model_mm']);p.plot(x,a/a.sum()*100,'--o',color=c,alpha=.9,markersize=4,label=k)
 p.set_ylim(0,100);p.set_xticks(x,['3〜5月','6〜8月','9〜11月','12〜2月']);p.set_title(label,loc='left',weight='bold');p.grid(axis='y',alpha=.18);p.set_ylabel('年降水に占める割合（%）')
h,l=ax.ravel()[0].get_legend_handles_labels();fig.legend(h,l,ncol=6,loc='outside lower center',frameon=False);fig.suptitle('WORLD113｜実世界の降水季節構成とLIVS候補の固定地点比較\n絶対雨量の直接一致ではない / NASA POWER 2001–2020平年 / 20有効陸点中の6点',fontsize=16,weight='bold');fig.savefig(o/'LIVS-WORLD113-seasonal-calibration.png',bbox_inches='tight')
