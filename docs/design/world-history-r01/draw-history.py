from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.lines import Line2D
from PIL import Image
P=Path(__file__).resolve().parent
r=json.load(open(P/'history-review.json'));ev={e['event_id']:e for e in r['events']};regions=r['regions']
fm.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':11,'axes.unicode_minus':False})
bg='#f5f1e7';fg='#263b42';fig=plt.figure(figsize=(15,11.7),facecolor=bg)
ax=fig.add_axes([.25,.12,.49,.70]);bx=fig.add_axes([.765,.12,.205,.70],sharey=ax)
fig.text(.04,.951,'LIVS  |  WORLD67  各地域の文明史・時代の流れ',fontsize=24,weight='bold',color=fg)
fig.text(.04,.91,'最初の都市文明：約7,200世界年前（候補）   •   17の地域史を並行設計   •   年代・史実は仮案',fontsize=13,color='#586d70')
fig.text(.25,.867,'全体の時間軸',fontsize=14,weight='bold',color=fg);fig.text(.765,.867,'近現代を拡大',fontsize=14,weight='bold',color=fg)
# Main axis chronology; late time is expanded separately, independent regional events not stage locks.
pc=['#e7dfc9','#ece1d9','#e0eadb','#dde8ec','#e5dfeb','#e2eaf1','#efe5d9']
for p,c in zip(r['periods'],pc):
 for a in [ax,bx]:a.axvspan(*p['span'],color=c,alpha=.85,zorder=0)
for i in range(len(regions)):
 if i%2: 
  for a in [ax,bx]:a.axhspan(i-.5,i+.5,color='white',alpha=.25,zorder=1)
colors=['#9a7e53','#ad5139','#397b82','#51478c'];marks=['o','s','D','^']
for i,n in enumerate(regions):
 es=[ev[e] for e in n['event_ids']]
 for a in [ax,bx]:
  start=es[0]['time_relative_world_year'];a.plot([start,0],[i,i],color='#b0aba1',lw=.8,zorder=2)
  for j,e in enumerate(es):
   t=e['time_relative_world_year'];a.scatter(t,i,s=60,color=colors[j],marker=marks[j],edgecolor='white',linewidth=.7,zorder=4)
 # show industry year on enlarged panel; no implied continuous occupation past marker
 t=es[-1]['time_relative_world_year'];bx.annotate(f'{abs(t)}年前',(t,i),xytext=(6,0),textcoords='offset points',va='center',fontsize=9,color='#443d62')
for a in [ax,bx]:
 a.set_ylim(len(regions)-.45,-.55);a.set_facecolor(bg);a.set_axisbelow(True);a.grid(axis='x',color='#7b8c8c',alpha=.20);a.tick_params(length=0,labelcolor=fg)
 for sp in a.spines.values():sp.set_visible(False)
ax.set_xlim(-8000,0);ax.set_xticks([-8000,-6000,-4000,-2000,0]);ax.set_xticklabels(['8000年前','6000年前','4000年前','2000年前',''])
bx.set_xlim(-500,0);bx.set_xticks([-500,-250,0]);bx.set_xticklabels(['500年前','250年前','現代']);bx.tick_params(axis='y',labelleft=False)

for p in r['periods'][:5]:
 a,b=p['span'];ax.text((a+b)/2,1.012,p['label'].replace('先史・地域生活','先史').replace('古代文明の成立','古代文明').replace('広域交流・政治変化','広域交流').replace('海洋・交易の拡大','海洋交易'),transform=ax.get_xaxis_transform(),ha='center',va='bottom',fontsize=9,color=fg)
ax.set_yticks(range(len(regions)));ax.set_yticklabels([n['region_id']+'  '+n['label'] for n in regions],fontsize=11.2)
for i in [4.5,6.5,9.5,11.5,13.5,15.5]:
 for a in [ax,bx]:a.axhline(i,color='#778b8b',alpha=.45,lw=.7)
legend=[Line2D([0],[0],marker=m,color=c,markersize=8,linestyle='None',label=l) for m,c,l in zip(marks,colors,['生活圏の形成例','都市・地域制度','広域連携','工業・技術の到達例'])]
fig.legend(handles=legend,loc='lower left',bbox_to_anchor=(.04,.064),ncol=4,frameon=False,fontsize=13)
fig.text(.04,.029,'点は比較時点、横線は時間軸。同一政体の存続を意味しない。実際の歴史・固有暦・国境・文化圏・人口は未決。',fontsize=11.5,color='#586d70')
fig.savefig(P/'LIVS-WORLD-HISTORY-01.png',dpi=140,facecolor=bg);plt.close(fig)
f=P/'LIVS-WORLD-HISTORY-01.png';Image.open(f).convert('RGB').quantize(colors=256,method=Image.Quantize.MEDIANCUT).save(f,optimize=True)
