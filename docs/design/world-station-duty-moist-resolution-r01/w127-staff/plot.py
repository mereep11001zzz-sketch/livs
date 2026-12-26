from pathlib import Path
import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
a=json.loads((P/'exact/comparison.json').read_text())
b=json.loads((P/'audit.json').read_text())['rows']
e=json.loads((P/'exact/audit.json').read_text())['rows']
b=b[:4]+[next(q for q in e if q['scenario'].startswith('exact_duration'))]
names=['Baseline','Match','Stagger','Both','Exact shifts\n+ stagger']
fig,axs=plt.subplots(2,2,figsize=(12,8),layout='constrained')
labels=['N18-U04','N21-U05'];colors=['#267c91','#ba6942'];x=np.arange(5)
for n in range(2):
 h=[q['hubs'][n] for q in a];g=[q['hubs'][n] for q in b]
 for ax,vals,title,ylabel in [
 (axs[0,0],[r['on_time'] for r in h],'On time: no shared queue proxy','Workers'),
 (axs[0,1],[r['lift_legs'] for r in h],'Planned lift legs, both directions','Lift legs'),
 (axs[1,0],[r['peak_departures_per_15min'] for r in g],'Peak planned departures / 15 min','Workers'),
 (axs[1,1],[r['departure_earlier_person_min']/h[0]['workers'] for r in g],'Earlier departure (planned incl. no-path)','Person-min / worker')]:
  v=ax.bar(x+(n-.5)*.36,vals,width=.34,color=colors[n],label=labels[n]);ax.bar_label(v,fmt='%.0f',fontsize=8,padding=2)
  ax.set_xticks(x,names);ax.set_title(title,fontweight='semibold');ax.set_ylabel(ylabel);ax.spines[['top','right']].set_visible(False);ax.set_ylim(0,max(ax.get_ylim()[1],max(vals+[1])*1.18));ax.grid(axis='y',alpha=.15)
axs[0,0].legend(loc='lower right')
fig.suptitle('LIVS WORLD127 | staffing schedule isolation\n376 same workers · 86,460 nominal work person-min retained · no arrival claim',fontsize=15,fontweight='bold')
fig.savefig(P/'LIVS-WORLD127-staffing.png',dpi=130)
