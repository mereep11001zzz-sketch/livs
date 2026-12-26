from pathlib import Path
import json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt,numpy as np
P=Path(__file__).parent
data=json.load(open(P/'comparison.json'))['rows']
order=['baseline','route-normal','historic-half','historic-full','historic-double','route-historic-double','baseline-power','route-power','announced-power','route-announced-power','baseline-water','route-water']
labels=['W128 combined baseline','New passive corridor','History weight 0.5','History weight 1','History weight 2','Corridor + history 2','W128 power outage','Corridor power outage','Announced outage route advice','Corridor + outage advice','W128 water outage','Corridor water outage']
m={r['tag']:r for r in data}
rows=[m[k] for k in order if k in m];labs=[lab for k,lab in zip(order,labels) if k in m]
y=np.arange(len(rows));fig,(a,b,c)=plt.subplots(1,3,figsize=(15,7.4),gridspec_kw={'width_ratios':[1.4,1,1.1]});left=np.zeros(len(rows))
for k,label,col in [('home_returned','Home returned','#26775f'),('out_no_path','No path','#a84646'),('out_facility_queue','Facility wait','#d3a653'),('return_edge_queue','Return queue','#5678a8'),('activity_end','Still active','#87669b'),('out_edge_queue','Outbound queue','#a4a4a4'),('out_travel_end','Outbound travel','#c2c4b5'),('return_no_path','No return route','#422c50'),('return_travel_end','Return travel','#9c89bb'),('return_gate_queue','Exit queue','#83a4ae')]:
 v=np.array([r['totals'].get(k,0) for r in rows]);a.barh(y,v,left=left,label=label,color=col);left+=v
for i,r in enumerate(rows):a.text(r['totals']['home_returned']-30,i,str(r['totals']['home_returned']),ha='right',va='center',color='white',fontsize=9)
a.set_yticks(y,labs);a.invert_yaxis();a.set_xlim(0,7414);a.set_xlabel('Fixed 7,414 daily tours');a.legend(loc='upper left',bbox_to_anchor=(0,-.15),fontsize=8,ncol=2)
for k,label,col in [('staff_assigned','Assigned','#d9dde2'),('staff_reached','Reached','#80a0b9'),('staff_on_time','On time','#315a85')]:b.barh(y,[r['totals'][k] for r in rows],label=label,color=col)
for i,r in enumerate(rows):b.text(r['totals']['staff_on_time']-4,i,str(r['totals']['staff_on_time']),ha='right',va='center',color='white',fontsize=9)
b.set_yticks(y,[]);b.invert_yaxis();b.set_xlim(0,376);b.set_xlabel('Staff persons');b.legend(loc='upper left',bbox_to_anchor=(0,-.15),fontsize=8)
for i,r in enumerate(rows):c.barh(i,r['gates_minutes']['staff_gate_ticks'],color='#517c75');c.text(r['gates_minutes']['staff_gate_ticks']+100,i,f"{r['gates_minutes']['staff_gate_ticks']:,.0f}",va='center',fontsize=9)
c.set_yticks(y,[]);c.invert_yaxis();c.set_xlabel('Staff-ready facility-minutes');c.set_xlim(0,max(r['gates_minutes']['staff_gate_ticks'] for r in rows)*1.18)
fig.suptitle('LIVS WORLD129 | Fixed population: contour route × queue advice × outage',fontsize=15)
fig.text(.5,.018,'Design replay, not an operational guarantee. Same duties and demand; physical route and facility construction not certified.',ha='center',fontsize=9)
fig.subplots_adjust(left=.25,right=.97,top=.87,bottom=.26,wspace=.25);fig.savefig(P/'LIVS-WORLD129-daily-comparison.png',dpi=160)
