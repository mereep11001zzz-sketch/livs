import json,numpy as np
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt,font_manager
D=Path(__file__).parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':12,'axes.spines.top':False,'axes.spines.right':False})
r=json.loads((D/'digital-review.json').read_text())
f,a=plt.subplots(figsize=(13,6));f.patch.set_facecolor('#f9fafb')
keys=['normal','backhaul_outage','power_outage','local_backup','restored'];names=['基準条件','外部回線途絶','設備電力停止','地域バックアップ','復旧']
colors=['#359889','#526c9d','#d9dfe6'];labels=['地域内接続','外部接続','未接続']
fields=['local_connected','remote_connected','unserved']
for y,k in enumerate(keys):
 s=r['world']['scenario'][k];left=0
 for field,col in zip(fields,colors):
  v=s[field]/1e6
  if v:
   a.barh(y,v,left=left,height=.58,color=col)
   if v>7:a.text(left+v/2,y,f'{v:.1f}',ha='center',va='center',fontweight='bold',color='#334155' if field=='unserved' else 'white')
   left+=v
a.set_yticks(range(5),names);a.invert_yaxis();a.set_xlim(0,135);a.set_xlabel('仮の同時接続枠（百万）');a.grid(axis='x',alpha=.15)
a.legend([plt.Rectangle((0,0),1,1,color=c) for c in colors],labels,loc='lower center',bbox_to_anchor=(.5,-.28),ncol=3,frameon=False)
f.suptitle('LIVS WORLD98 ｜ 通信網とデジタル生活',x=.035,y=.977,ha='left',fontsize=22,fontweight='bold')
f.text(.035,.88,'172国・528需要区｜W86同時接続需要封筒 1億3,500万を維持',fontsize=13)
f.text(.035,.028,'仮条件の比較。加入者数・実回線容量・世界的な障害率を示すものではない。',fontsize=10,color='#596477')
f.subplots_adjust(top=.81,bottom=.23,left=.18,right=.97)
f.savefig(D/'world98-digital.png',dpi=150,facecolor=f.get_facecolor())
