import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
r=json.load(open(P/'alternative-matching.json'))['rows']
fig,axs=plt.subplots(1,2,figsize=(12,5.3),sharey=True)
for ax,h in zip(axs,['N18-U04','N21-U05']):
 rs=[x for x in r if x['hub_id']==h];x=range(len(rs));w=.23
 b=ax.bar([i-w for i in x],[y['workers'] for y in rs],w,label='Rostered people',color='#777a80')
 c=ax.bar(x,[y['original_compatible_both'] for y in rs],w,label='Original commute proxy',color='#116da0')
 d=ax.bar([i+w for i in x],[y['alternatives'][0]['matched_both_proxy'] for y in rs],w,label='Same-skill matching proxy',color='#db762f')
 for z in [b,c,d]:ax.bar_label(z,padding=2,fontsize=9)
 ax.set_xticks(list(x),['Compact\n75%','Compact\n100%','Pruned\n75%','Pruned\n100%'])
 ax.set_title(h);ax.set_ylim(0,300);ax.grid(axis='y',alpha=.25);ax.set_axisbelow(True)
axs[0].set_ylabel('Workers on time and home by midnight (proxy)')
fig.legend(*axs[0].get_legend_handles_labels(),loc='upper center',ncol=3,bbox_to_anchor=(.5,.88))
fig.suptitle('WORLD126 staff assignment and route constraints',fontsize=16,y=.98)
fig.text(.5,.025,'Ordinary walk; one full headway per lift; no shared queue. 03:00 start has no gain over 04:00. No verified skills.',ha='center',fontsize=10)
fig.tight_layout(rect=(0,.065,1,.81))
fig.savefig(P/'LIVS-WORLD126-operation.png',dpi=150)
