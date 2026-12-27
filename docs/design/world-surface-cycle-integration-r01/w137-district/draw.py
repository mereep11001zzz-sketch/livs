import csv,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
p=Path(__file__).resolve().parent;q={x['scenario']:x for x in json.load(open(p/'results.json'))['summary']}
d=list(csv.DictReader(open(p/'daily.csv')))
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
def compare(names,labels,title,file,metrics):
 fig,axes=plt.subplots(2,2,figsize=(13,8),layout='constrained');fig.suptitle(title,fontproperties=font,fontsize=18)
 for ax,(key,label) in zip(axes.flat,metrics):
  bars=ax.bar(range(len(names)),[q[n][key] for n in names],color=['#8999a5']+['#479b97']*(len(names)-1))
  ax.set_title(label,fontproperties=font);ax.set_xticks(range(len(names)),labels,fontproperties=font,rotation=25,ha='right');ax.grid(axis='y',alpha=.2)
  for b in bars:ax.text(b.get_x()+b.get_width()/2,b.get_height(),str(int(b.get_height())),ha='center',va='bottom',fontsize=9)
  ax.margins(y=.15)
 fig.savefig(p/file,dpi=145)
compare(['H13_BASE_56','UNQUALIFIED_56','NO_RELEASE_56','NO_TRAVEL_PERMISSION_56','COVER_56','REBOOK_56'],['基準','資格なし','勤務解除なし','移動許可なし','資格・交代・移動','本人同意で再予約'],'WORLD137｜診療所：人員・資格・勤務・予約の因果比較','WORLD137-clinic-compare.png',[('consult_original_failed','元時刻の診療不成立'),('consult_eventual_unserved','最終未成立'),('consult_rebooked','再予約成立'),('service_staff_gap_min','代替勤務によるサービス欠員 分')])
fig,axes=plt.subplots(2,2,figsize=(13,8),layout='constrained')
fig.suptitle('WORLD137｜世界年境界を跨ぐ112日間（予約・在庫を維持）',fontproperties=font,fontsize=18)
names=['BOUNDARY_DISASTER_NO_RIGHTS_112','BOUNDARY_DISASTER_RIGHTS_112','BOUNDARY_RIGHTS_CEREAL_RETRY_112']
for ax,k,label in zip(axes.flat,['meal_planned_ok','cereal_ration_ok','ride_blocked','clinic_pending'],['計画食 日8回','穀物配給 日8人回','乗車拒否','診療再予約待ち']):
 for n,l,c in zip(names,['権限なし','迂回権限あり','2貨物枠＋穀物再送'],['#c76d54','#6b83ac','#279d91']):
  rr=[x for x in d if x['scenario']==n];ax.plot([int(x['day'])+1 for x in rr],[float(x[k]) for x in rr],color=c,lw=1.4,label=l)
 ax.axvspan(54.5,59.5,alpha=.15,color='red');ax.axvline(56.5,ls='--',color='gray');ax.set_title(label,fontproperties=font);ax.set_xlabel('世界日',fontproperties=font);ax.grid(alpha=.2)
axes[1,0].legend(prop=font)
fig.savefig(p/'WORLD137-year-boundary.png',dpi=145)
region=[n for n in q if n.startswith('REGION_')]
if region:
 names=region; labels=[n.removeprefix('REGION_').replace('_',' ') for n in names]
 compare(names,labels,'WORLD137｜日次地域供給率から街区の112日連続負荷へ','WORLD137-regional-day-input.png',[('planned_meal_ok','計画食成立 / 896'),('cereal_ration_ok','穀物配給成立 / 896'),('direct_water_blocked_l','試行した水要求の拒否 L'),('consult_eventual_unserved','診療最終未成立')])
