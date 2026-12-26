#!/usr/bin/env python3
"""Static group-local seasonal rainfall contrast; source only, not LIVS or measured station."""
from pathlib import Path
import json, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
D=Path(__file__).parent
groups=json.loads((D/'paired-comparison.json').read_text())
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
fig,axs=plt.subplots(4,3,figsize=(14,14.5),facecolor='#f8f7f2');fig.subplots_adjust(left=.075,right=.965,top=.845,bottom=.075,hspace=.56,wspace=.32)
fig.text(.045,.965,'WORLD114  |  地球気候・地域内の季節降水を比較',ha='left',fontsize=24,fontweight='bold',color='#173f4a')
fig.text(.045,.932,'NASA POWER MERRA-2 2001–2020／36地点・12組。地球の実データ（再解析）でありLIVSの採用値ではない。',fontsize=11.5,color='#385660')
colors=['#90b5a5','#4085b3','#e3b66d','#7a7aaf'];seasons=['MAM','JJA','SON','DJF'];labels=['3–5月','6–8月','9–11月','12–2月']
for k,(lab,col) in enumerate(zip(labels,colors)):fig.text(.055+k*.18,.895,'■ '+lab,fontsize=11,color=col,fontweight='bold')
for ax,g in zip(axs.flat,groups):
 v=g['sites'];ids=[x['id'].split('-',1)[1] for x in v];tot=[x.get('annual_P_mm') or 0 for x in v];mx=max(tot)
 base=np.zeros(3)
 for s,col in zip(seasons,colors):
  a=np.array([x['seasonal_P_mm'][s] if x['status']=='received' else 0 for x in v]);ax.bar(np.arange(3),a,bottom=base,color=col,width=.58);base+=a
 for i,x in enumerate(v):
  if x['status']=='received':ax.text(i,tot[i]+mx*.035,f'{tot[i]:.0f}',ha='center',fontsize=10,color='#183f4a')
  else:ax.text(i,mx*.05,'未取得',ha='center',fontsize=10)
 ax.set_xticks(np.arange(3));ax.set_xticklabels([f"{k}\n{(x.get('source_grid_height_m') or 0):.0f}m" for k,x in zip(ids,v)],fontsize=9)
 ax.set_ylim(0,max(1,mx*1.18));ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True);ax.tick_params(axis='y',labelsize=9);ax.spines[['top','right']].set_visible(False);ax.set_ylabel('mm/地球年',fontsize=8.5)
 flags=[]
 if not g.get('independent_complete_series_within_group',False):flags.append('同一系列')
 if not g.get('highland_role_confirmed_in_grid_elevation',False):flags.append('標高役割未解像')
 if not g.get('all_three_source_land',False):flags.append('水面疑義')
 ax.set_title(g['group']+(' ｜ '+ '・'.join(flags) if flags else ''),loc='left',fontsize=11.5,fontweight='bold',color='#173f4a')
fig.text(.045,.035,'各パネル縦軸は組内の比較用（異なる目盛）。下段のmはNASA格子平均標高。近接点は同じ格子を共有し、実地の高低差を解像しない場合がある。',fontsize=10.3,color='#385660')
fig.savefig(D/'LIVS-WORLD114-paired-seasonal-reference.png',dpi=140,facecolor=fig.get_facecolor());plt.close(fig)
