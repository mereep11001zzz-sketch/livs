from pathlib import Path
import json,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
p=Path(__file__).resolve().parent;r=json.load(open(p/'PHYSICAL-CLOCK-DYNAMICS.json'));fig,ax=plt.subplots(figsize=(7,4))
for name in sorted(set(x['case'] for x in r)):
 a=sorted([x for x in r if x['case']==name],key=lambda x:-x['control_tick']);base=a[0]['served_m3'];ax.plot([x['control_tick']/200 for x in a],[100*(x['served_m3']/base-1) for x in a],'.-',label=name)
ax.axhline(0,color='black',linestyle=':');ax.set(xscale='log',xlabel='Physical control period (s)',ylabel='Delivery difference from 0.5s (%)',title='Different policy, not planner mesh error',xticks=[.125,.25,.5],xticklabels=['0.125','0.25','0.5']);ax.legend();fig.tight_layout();fig.savefig(p/'r26-physical-clock-delta.png',dpi=140)
