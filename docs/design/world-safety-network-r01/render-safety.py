import json, matplotlib
matplotlib.use('Agg')
from pathlib import Path
from matplotlib import pyplot as plt,font_manager
D=Path(__file__).parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':12,'axes.spines.top':False,'axes.spines.right':False})
r=json.loads((D/'safety-review.json').read_text())
fig,(a,b)=plt.subplots(1,2,figsize=(14,6),gridspec_kw={'width_ratios':[1.15,1]})
fig.patch.set_facecolor('#f9fafb')
keys=['domestic_road','domestic_road_sea','all_corridors_hypothetically_permitted']; labels=['国内・道路のみ','国内・道路＋海路','全経路を仮に許可']
for y,(k,l) in enumerate(zip(keys,labels)):
    n=r['route_review'][k]['hubs_with_other_hub'];m=356-n
    a.barh(y,n,color='#3c8d88',height=.5)
    if m:a.barh(y,m,left=n,color='#d8dde5',height=.5)
    a.text(n/2,y,str(n),ha='center',va='center',color='white',fontweight='bold')
    if m:a.text(n+m/2,y,str(m),ha='center',va='center',color='#334155',fontweight='bold')
a.set_yticks(range(3),labels);a.invert_yaxis();a.set_xlim(0,356);a.set_xlabel('都市中心候補（全356）')
a.set_title('他の中心へつながる候補｜緑',loc='left',fontweight='bold')
a.grid(axis='x',alpha=.15)
keys=['urban','rural'];labels=['都市356区','地方172区']
for y,(k,l) in enumerate(zip(keys,labels)):
    t=r[k]['medical_request_14d'];c=r[k]['medical_service_ceiling_W95']
    b.barh(y,c/10000,color='#477fa9',height=.5)
    b.barh(y,(t-c)/10000,left=c/10000,color='#d8dde5',height=.5)
    b.text(c/20000,y,f'{c/10000:.1f}',ha='center',va='center',color='white',fontweight='bold')
    b.text((t+c)/20000,y,f'{(t-c)/10000:.1f}',ha='center',va='center',color='#334155',fontweight='bold')
b.set_yticks(range(2),labels);b.invert_yaxis();b.set_xlim(0,75);b.set_xlabel('仮需要・提供上限（万件 / 14世界日）')
b.set_title('W95医療救急枠を引継ぎ｜青',loc='left',fontweight='bold');b.grid(axis='x',alpha=.15)
fig.suptitle('LIVS WORLD97 ｜ 防災・消防・救急・公共安全',x=.04,y=.97,ha='left',fontsize=21,fontweight='bold')
fig.text(.04,.907,'172国域・528需要区。地形・交通・管轄・既存医療枠を照合し、広域応援の成立条件を分離。',fontsize=11)
fig.text(.04,.075,'灰色は候補接続なし／仮需要の未接続分。実際の到着時間・災害発生率・施設・人員ではない。',fontsize=10,color='#596477')
fig.text(.04,.04,'地方172区は実際の集落座標・経路が未確定。全経路許可は比較上の仮定で、実際の国境協定ではない。',fontsize=10,color='#596477')
fig.subplots_adjust(left=.16,right=.97,top=.80,bottom=.21,wspace=.45)
fig.savefig(D/'world97-safety.png',dpi=150,facecolor=fig.get_facecolor())
