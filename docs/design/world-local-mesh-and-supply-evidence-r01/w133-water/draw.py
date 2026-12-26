import csv
from pathlib import Path
import numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
P=Path(__file__).resolve().parent
font=font_manager.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']=font.get_name()
country=['P143','P144','P145','P146','P147'];labels=['サーヴェル','ラデーヴァ','タルミール','カディーム','テルマリス']
annual=list(csv.DictReader(open(P/'annual-other-source-bounds.csv')))
rows=list(csv.DictReader(open(P/'storage-outage-14d.csv')))
fig,ax=plt.subplots(1,2,figsize=(14,5.5),layout='constrained')
x=np.arange(5)
for i,(cap,drought,l) in enumerate([(1.,1.,'全量回収（上限）'),(.5,.5,'50%回収・半量干ばつ')]):
 vals=[float(next(r['minimum_daily_other_source_m3'] for r in annual if r['country_id']==c and r['time_mapping']=='HYPOTHETICAL_14_WORLD_DAYS' and float(r['capture_fraction'])==cap and float(r['drought_fraction'])==drought)) for c in country]
 ax[0].bar(x+(-.18 if i==0 else .18),vals,width=.33,label=l)
ax[0].set_xticks(x,labels,rotation=22);ax[0].set_ylabel('他水源の算術下限 m³ / 仮想世界日');ax[0].set_title('W109季節量を14日へ割当てる仮比較');ax[0].legend()
for s,l in [(0.25,'国内25%'),(.5,'国内50%'),(.75,'国内75%')]:
 rr=[r for r in rows if r['country_id']=='P147' and float(r['local_share'])==s and r['condition']=='3d_pipe_plus_7d_drought']
 ax[1].plot([int(r['storage_initial_days']) for r in rr],[float(r['failed_net_m3']) for r in rr],marker='o',label=l)
ax[1].set_title('テルマリス｜3日管断＋7日干ばつ');ax[1].set_xlabel('初期満水貯蔵（日相当）');ax[1].set_ylabel('14日間の未給水量 m³');ax[1].legend()
for a in ax:a.grid(alpha=.18)
fig.suptitle('WORLD133｜供給は未確定：旧流出量と仮想配水・貯蔵の不足条件',fontsize=16)
fig.savefig(P/'LIVS-WORLD133-water.png',dpi=150)
