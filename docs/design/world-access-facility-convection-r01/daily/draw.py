import json,sys
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
tag=sys.argv[1] if len(sys.argv)>1 else 'comparison'
a=json.load(open(P/(tag+'-summary.json')))
labels={'W123_exact_replay':'W123 replay, all ordinary','profile_only_10pct':'Original routes, 10% step-free','stairs_10pct':'Stairs only, 10% step-free','ramps_paths_10pct':'Ramps, 10% step-free','all_geometry_10pct':'Stairs + ramps, 10% step-free','facility_only':'Facility screen only, ordinary','combined_10pct':'Combined, 10% step-free','combined_0pct':'Combined, all ordinary','combined_20pct':'Combined, 20% step-free'}
d=a['scenarios']; names=list(d)
fig,(ax,bx)=plt.subplots(1,2,figsize=(15,7.5),gridspec_kw={'width_ratios':[2.4,1]})
colors=['#287d86','#e2a13a','#b54c60']; cats=['home_returned','out_no_path','out_facility_queue']
y=range(len(names)); left=[0]*len(names)
for c,color,legend in zip(cats,colors,['Returned by day end','No path','Waiting at facility']):
 z=[d[n][c] for n in names];ax.barh(list(y),z,left=left,color=color,label=legend,height=.68)
 for i,v in enumerate(z):
  if c=='home_returned':ax.text(left[i]+v/2,i,str(v),ha='center',va='center',color='white',fontsize=9)
 left=[u+v for u,v in zip(left,z)]
ax.set_yticks(list(y),[labels[n] for n in names]);ax.invert_yaxis();ax.set_xlim(0,9250);ax.set_xticks(range(0,7500,1000));
for i,n in enumerate(names):
 ax.text(7900,i,str(d[n]['out_no_path']),ha='center',va='center',fontsize=9,color='#72500c')
 ax.text(8850,i,str(d[n]['out_facility_queue']),ha='center',va='center',fontsize=9,color='#912e48')
ax.text(7900,-.50,'No path',ha='center',fontsize=9,color='#72500c');ax.text(8850,-.50,'Queue',ha='center',fontsize=9,color='#912e48');ax.set_xlabel('People / paired daily episodes');ax.set_title('All 6 districts; same 7,414 requested round trips',loc='left',fontsize=12)
ax.legend(loc='lower center',bbox_to_anchor=(.5,-.14),ncol=3,frameon=False)
rows=[r for r in a['rows'] if r['scenario']=='combined_10pct']
if rows:
 for i,r in enumerate(rows):
  z=r['totals'];n=z['requested_tours'];vals=[100*z[c]/n for c in cats];l=0
  for val,col in zip(vals,colors):
   bx.barh(i,val,left=l,height=.68,color=col);l+=val
  bx.text(98,i,f"{z['home_returned']}/{n}",ha='right',va='center',fontsize=9,color='#111',bbox=dict(facecolor='white',edgecolor='none',alpha=.85,pad=1.4))
 bx.set_yticks(range(len(rows)),[r['hub_id'] for r in rows]);bx.invert_yaxis();bx.set_xlim(0,100);bx.set_xlabel('Requested episodes (%)');bx.set_title('Combined 10% by district',loc='left',fontsize=12)
for aa in [ax,bx]:aa.spines[['top','right']].set_visible(False);aa.grid(axis='x',alpha=.15);aa.set_axisbelow(True)
fig.suptitle('WORLD124 · access geometry and conditional facility capacity',x=.03,ha='left',fontweight='bold',fontsize=18)
fig.text(.03,.02,'Planning sensitivity only. Step-free share is hypothetical; no verified built route, operating facility, or external transit.',fontsize=10,color='#555')
fig.subplots_adjust(left=.25,right=.98,bottom=.16,top=.88,wspace=.4)
fig.savefig(P/'LIVS-WORLD124-daily-comparison.png',dpi=130)
