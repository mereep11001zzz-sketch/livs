import csv,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
p=Path(__file__).resolve().parent
r=json.load(open(p/'results.json'));q={s['scenario']:s for s in r['summary']}
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
def compare(names,labels,title,file):
 fig,axes=plt.subplots(2,2,figsize=(13,8),layout='constrained')
 fig.suptitle(title,fontproperties=font,fontsize=19)
 MetricKeys=['planned_meal_ok','direct_energy_blocked_wh','facility_closed_days','ride_blocked'] if 'energy-staff' in file else ['planned_meal_ok','cereal_ration_ok','direct_water_blocked_l','ride_blocked']
 MetricLabels=['計画食事成立 / 448','直接拒否電力量 Wh','終業時停止施設日','乗車予約不成立'] if 'energy-staff' in file else ['計画食事成立 / 448','穀物配給成立 / 448（完全食ではない）','直接拒否水量 L','乗車予約不成立']
 for ax,key,caption in zip(axes.flat,MetricKeys,MetricLabels):
  bars=ax.bar(range(len(names)),[q[n][key] for n in names],color=['#6c889b']+['#329d92']*(len(names)-1))
  ax.set_title(caption,fontproperties=font);ax.set_xticks(range(len(names)),labels,fontproperties=font,rotation=28,ha='right');ax.grid(axis='y',alpha=.18)
  for b in bars:ax.text(b.get_x()+b.get_width()/2,b.get_height(),str(int(b.get_height())),ha='center',va='bottom',fontsize=9)
  if key in ('planned_meal_ok','cereal_ration_ok'):ax.set_ylim(0,500)
 fig.savefig(p/file,dpi=140)
compare(['H0_BASE','H1_WATER_SMALL','H2_WATER_EXPAND','H3_MEALS_PRELOAD','H4_CARGO_DETOUR','H5_RIDER_DETOUR','H6_BOTH_DETOURS','H10_SHARED_ONLY'],['基準','水槽小','水槽増','食事備蓄','貨物迂回','乗客迂回','両方迂回','共用1枠'],'WORLD136｜街区の水・食事・輸送を分けて比較','WORLD136-district-interventions.png')
compare(['REGIONAL_J_JOINT','REGIONAL_K_LIMITED_DONOR','REGIONAL_M_NO_RIGHTS','REGIONAL_N_SHARED_ROAD','REGIONAL_N_3_SLOTS','REGIONAL_O_RESERVE_CLOSURE','REGIONAL_O_PLUS_DETOURS'],['気候校正','供給制約','権限なし','道路共用','道路+1枠','地域備蓄','備蓄＋迂回'],'WORLD136｜地域の有限物量と街区の受入条件','WORLD136-regional-interface.png')
compare(['H6_BOTH_DETOURS','H12_GRID_STAFF','H13_ENERGY_BUFFER'],['両迂回','停電・欠勤','蓄電容量増'],'WORLD136｜物流復旧後も電力・人材の条件は残る','WORLD136-energy-staff.png')
