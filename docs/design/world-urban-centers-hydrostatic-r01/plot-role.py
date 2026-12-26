import json,pathlib,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
p=pathlib.Path(__file__).resolve().parent
s=json.loads((p/'role-summary.json').read_text())
fig,ax=plt.subplots(figsize=(10.5,5.2),dpi=160)
fig.patch.set_facecolor('#f7f9fb');ax.set_facecolor('#f7f9fb')
roles=['port','airport','rail_station'];names=['Port','Airport','Rail station']; colors=['#23689b','#e79d3c','#d6dce4']
for y,k in enumerate(roles):
 r=s['by_role'][k]; n=[r['retained_legacy_access'],r['new_local_only_geometry'],r['unresolved']]
 start=0
 for v,c in zip(n,colors):
  ax.barh(y,v,left=start,height=.52,color=c)
  if v>10: ax.text(start+v/2,y,str(v),va='center',ha='center',color=('white' if c==colors[0] else '#263444'),fontweight='bold',fontsize=11)
  start+=v
 ax.text(start+7,y,f"{start} refs   |   +{n[1]} local",va='center',fontsize=10,color='#263444')
ax.set_yticks(range(3),names,fontsize=13);ax.invert_yaxis()
ax.set_xlim(0,420);ax.set_xlabel('Existing facility reference IDs  /  candidate geometry only',fontsize=10)
ax.spines[['top','right','left']].set_visible(False); ax.spines['bottom'].set_color('#a9b5c3')
ax.tick_params(axis='y',length=0);ax.grid(axis='x',alpha=.18);ax.set_axisbelow(True)
fig.text(.12,.93,'WORLD122  |  Keep the old center; add only necessary services',fontsize=16,fontweight='bold',color='#182a3b')
fig.text(.12,.875,'397 urban IDs · 823 facility references · no population relocation',fontsize=11,color='#536575')
from matplotlib.patches import Patch
ax.legend([Patch(color=x) for x in colors],['Existing access candidate','Local-only candidate','No geometry candidate'],loc='upper center',bbox_to_anchor=(.5,-.21),ncol=3,frameon=False,fontsize=10)
fig.text(.12,.035,'14 additional candidates; none has a verified 6% ground connection to the original anchor.  Not actual built facilities.',fontsize=9,color='#536575')
fig.subplots_adjust(left=.16,right=.98,top=.80,bottom=.25)
fig.savefig(p/'LIVS-WORLD122-facility-roles.png',bbox_inches='tight')
