import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
data={}
for tag in ['comparison','extra','operations','pruned-operations']:
 data.update(json.load(open(P/(tag+'-summary.json')))['scenarios'])
groups=[[
 ('W124_combined_10pct','W124 matched'),
 ('compact_access_only_10pct','Compact access only'),
 ('compact_facilities_only_10pct','Compact facilities only'),
 ('W125_combined_10pct','W125 compact, fixed role'),
 ('W125_conflict_pruned_10pct','Conflict-pruned network'),
 ('W125_same_role_fallback_10pct','Unpruned + role fallback'),
 ('W125_lift_day_outage_10pct','Outdoor lift day outage'),
 ('W125_indoor_lift_day_outage_20pct','Indoor outage, 20% step-free')],
 [('W125_combined_10pct','W125 all services assumed'),
 ('operation_candidate_75pct','Candidate skill 75%'),
 ('operation_candidate_100pct_upper','Candidate skill 100% upper'),
 ('operation_targeted_100pct_upper','Targeted 100% upper'),
 ('operation_qualified_shortage_75pct','Qualified shortage 75%'),
 ('operation_utility75_75pct','Utility + skill 75%'),
 ('operation_water_outage','Water outage'),
 ('operation_power_outage','Power outage / unknown supply'),
 ('pruned_operation_candidate_75pct','Pruned + candidate 75%'),
 ('pruned_operation_targeted_100pct_upper','Pruned + targeted100% upper')]]
colors=['#287b80','#e8a13b','#b54c60','#6b7097']
fig,ax=plt.subplots(1,2,figsize=(17,8),gridspec_kw={'width_ratios':[1,1]})
for pan,group,title in zip(ax,groups,['Access & facility geometry candidates','Conditional staffing / utility gates']):
 cats=['home_returned','out_no_path','out_facility_queue'];names=[name for k,name in group];keys=[k for k,name in group]
 vals=[[data[k][c] for k in keys] for c in cats]; vals.append([7414-sum(z) for z in zip(*vals)])
 y=range(len(keys));left=[0]*len(keys)
 for z,color in zip(vals,colors):
  pan.barh(list(y),z,left=left,color=color,height=.68)
  left=[a+b for a,b in zip(left,z)]
 for i,k in enumerate(keys):
  pan.text(data[k]['home_returned']/2,i,f"{data[k]['home_returned']:,}",ha='center',va='center',color='white',fontsize=9)
  for x,category,color in [(7800,'out_no_path','#755313'),(8900,'out_facility_queue','#912d44')]:
   pan.text(x,i,f'{data[k][category]:,}',ha='center',va='center',fontsize=9,color=color)
 pan.text(7800,-.52,'No path',ha='center',fontsize=9,color='#755313')
 pan.text(8900,-.52,'Queue',ha='center',fontsize=9,color='#912d44')
 pan.set_yticks(list(y),names,fontsize=9);pan.invert_yaxis();pan.set_xlim(0,9500);pan.set_xticks([0,2000,4000,6000]);pan.set_xlabel('Paired daily episodes of 7,414');pan.set_title(title,fontsize=13,loc='left')
 pan.spines[['top','right']].set_visible(False);pan.grid(axis='x',alpha=.12);pan.set_axisbelow(True)
fig.suptitle('WORLD125 · scheduled lift capacity and conditional facility operation',x=.03,ha='left',fontsize=19,fontweight='bold')
from matplotlib.patches import Patch
fig.legend([Patch(color=c) for c in colors],['Returned','No path','Facility pending','Other unfinished leg/activity'],loc='lower center',bbox_to_anchor=(.5,.075),ncol=4,frameon=False)
fig.text(.03,.025,'Fixed population & matched tours. Step-free share hypothetical (10% unless labeled); no actual construction, staff, utilities, or external transit certified.',fontsize=10,color='#444')
fig.subplots_adjust(left=.19,right=.98,bottom=.17,top=.88,wspace=.60)
fig.savefig(P/'LIVS-WORLD125-daily-comparison.png',dpi=140)
