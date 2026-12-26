import pathlib,sys,json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
p=pathlib.Path(sys.argv[1]);font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
if pathlib.Path(font).exists():font_manager.fontManager.addfont(font);plt.rcParams['font.family']=font_manager.FontProperties(fname=font).get_name()
plt.rcParams['axes.unicode_minus']=False
j=json.load(open(p/'Hstrict/coverage-review.json'));a=j['aggregate'];net=json.load(open(p/'Hstrict-network.json'))['summary']['scenarios'];base=a['fixed_historic']
keys=['fixed_historic','service_only50','multi50','target10_multi'];labels=['旧中心のみ','局地50のみ','両中心50','両中心10'];x=np.arange(4)
fig,axs=plt.subplots(1,3,figsize=(15.8,5.7),gridspec_kw={'width_ratios':[1.2,1.,1.]})
ax=axs[0];modes=[('walk5_grade12','徒歩5km・12%参考','#63979b'),('bus_road20_grade6','道路20km・6%参考','#d4a24b'),('road40_grade6','道路40km・6%参考','#5884a9')]
for i,(key,l,c) in enumerate(modes):
 v=[a[k][key]['covered_urban']/1e6 for k in keys];b=ax.bar(x+(i-1)*.23,v,.22,label=l,color=c);ax.bar_label(b,fmt='%.1f',fontsize=7,padding=1)
ax.set_title('局地人口カバー（重複除外）');ax.set_xticks(x,labels,rotation=15,ha='right');ax.set_ylabel('対象都市人口（百万人）');ax.set_ylim(0,145);ax.legend(fontsize=8);ax.grid(axis='y',alpha=.2)
ax=axs[1];keys2=['multi50','target10_multi'];xx=np.arange(2);inte=[];sep=[]
for k in keys2:
 v=a[k]['road40_grade6'];inte.append((v['historic_reachable_urban']-base['road40_grade6']['covered_urban'])/1e6);sep.append(v['independent_service_only_urban']/1e6)
b=ax.bar(xx,inte,label='旧中心と地形連続の増分',color='#248b78');ax.bar_label(b,labels=[f'{v:.2f}' if v>0 else '' for v in inte],fontsize=9,label_type='center')
b=ax.bar(xx,sep,bottom=inte,label='旧中心に未接続の増分',color='#bb6570');ax.bar_label(b,labels=[f'{v:.2f}' if v>0 else '' for v in sep],fontsize=9,label_type='center')
ax.set_title('40km6%の増分の内訳');ax.set_xticks(xx,['両中心50','両中心10']);ax.set_ylim(0,5.2);ax.set_ylabel('増分人口（百万人）');ax.legend(fontsize=8);ax.grid(axis='y',alpha=.2)
ax=axs[2];ks=['historic','multi50','target10multi'];xx=np.arange(3)
for i,(mode,lab,c) in enumerate([('road_and_sea_geometry_6pct','6%参考','#578ab2'),('road_and_sea_geometry_12pct','12%参考','#bf986e')]):
 v=[net[k]['grade_graphs'][mode]['historic_nodes_in_largest_component'] for k in ks];b=ax.bar(xx+(i-.5)*.32,v,.31,label=lab,color=c);ax.bar_label(b,fontsize=9,padding=1)
ax.set_title('道路＋海候補 最大連結群');ax.set_xticks(xx,['旧中心のみ','両中心50','両中心10'],rotation=12,ha='right');ax.set_ylabel('歴史拠点数（347?ではなく397中）');ax.set_ylim(0,400);ax.legend();ax.grid(axis='y',alpha=.2)
ax.set_ylabel('歴史拠点数（397中）')
fig.suptitle('WORLD122｜複数拠点の人口サービスと接続の違い',fontsize=19,fontweight='bold')
fig.text(.5,.025,'Hstrict粗格子・同領域・同都市割当の人口のみ算入。未割当通過感度あり。距離・勾配は実交通の検証値ではない。',ha='center',fontsize=11)
fig.subplots_adjust(top=.81,bottom=.18,left=.055,right=.98,wspace=.35)
fig.savefig(p/'LIVS-WORLD122-center-transport.png',dpi=170)
