import sys,csv,json,numpy as np,matplotlib,pathlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt,font_manager
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':10,'figure.facecolor':'#f7f8fa','axes.facecolor':'#f7f8fa','axes.spines.top':False,'axes.spines.right':False})
out=pathlib.Path(sys.argv[1]);r=list(csv.DictReader(open(sys.argv[2])));D={(q['station_id'],q['season'],int(q['utc_hour']),int(q['pressure_hPa']),q['variable']):q for q in r}
stations=[('MUM00041256','マスカット（オマーン）'),('MUM00041316','サラーラ（オマーン南部）'),('AEM00041217','アブダビ（UAE）'),('JAM00047646','館野（日本）')]
levels=[925,850,700,500];variables=[('U_ms','東西風（m/s）'),('T_C','気温（℃）'),('q_gkg','比湿（g/kg、露点由来）')]
fig,ax=plt.subplots(4,3,figsize=(12.8,10.3),dpi=150,layout='constrained',sharey=True)
for i,(st,name) in enumerate(stations):
 for k,(var,lab) in enumerate(variables):
  a=ax[i,k];a.set_ylim(960,470);a.set_yticks(levels);a.grid(alpha=.18);a.set_axisbelow(True)
  if var=='U_ms':a.axvline(0,color='#60717f',linewidth=.8)
  for s,c,l in [('DJF','#4e6fae','冬（12〜2月）'),('JJA','#e78c3b','夏（6〜8月）')]:
   vals=[];weak=[]
   for p in levels:
    q=D.get((st,s,0,p,var));good=bool(q and q['coverage_15_of_20_all_3_months']=='True' and q['mean']!='')
    vals.append(float(q['mean']) if good else np.nan);weak.append(float(q['mean']) if q and not good and q['mean']!='' else np.nan)
   a.plot(vals,levels,'-o',linewidth=2.2,color=c,markersize=4,label=l);a.scatter(weak,levels,s=26,facecolors='none',edgecolors=c)
  if i==0:a.set_title(lab,loc='left',weight='bold')
  if k==0:a.set_ylabel(name+'\n気圧 hPa')
  if i==3:a.set_xlabel(lab)
h,l=ax[0,0].get_legend_handles_labels();fig.legend(h,l,loc='outside lower center',ncol=2,frameon=False)
fig.suptitle('LIVS WORLD114｜実際の上空観測で、夏と冬の風・温度・水蒸気を比較\nNOAA IGRA 2.2　2001〜2020年・00 UTC　白抜き点は観測不足（校正対象外）',fontsize=15,weight='bold');fig.savefig(out/'LIVS-WORLD114-upper-observations.png',bbox_inches='tight')
# Role audit: valid correspondence != terrain match. Four independent columns.
z=json.load(open(out/'role-geometry-audit.json'));g=z['groups'];labels=['アンデス','オーストラリア','カスケード','ドファール','ハジャル','日本','レバント','地中海','ベンガル湾','西ガーツ','ナミブ','UAE'];keys=['all_valid_distinct_model_cells','all_distinct_Earth_climate_series','Earth_grid_highland_highest','D_highland_highest','both_order_and_distinct'];clabel=['LIVS別陸格子','地球別気候系列','地球参照 高地が最高','LIVS 高地が最高','両側一致']
v=np.array([[int(x[k]) for k in keys] for x in g]);from matplotlib.colors import ListedColormap
fig,a=plt.subplots(figsize=(11.8,6.5),dpi=150,layout='constrained');a.imshow(v,aspect='auto',cmap=ListedColormap(['#e8c9b8','#7ab9a3']),vmin=0,vmax=1);a.set_xticks(range(5),clabel);a.set_yticks(range(len(g)),labels);a.tick_params(length=0)
for i in range(len(g)):
 for k in range(5):a.text(k,i,'○' if v[i,k] else '×',ha='center',va='center',fontsize=12,weight='bold',color='#163928' if v[i,k] else '#763f2c')
a.set_title('12代表環境｜観測点は地図上で対応しても、標高関係まで揃うとは限らない',loc='left',weight='bold');fig.suptitle('WORLD114｜地表資料の対応・標高順序の独立診断\n新しい採用判定ではない / 地図・地点は移動していない',weight='bold',fontsize=15);fig.savefig(out/'LIVS-WORLD114-reference-geometry.png',bbox_inches='tight')
