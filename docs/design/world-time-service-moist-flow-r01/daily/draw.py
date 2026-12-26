from pathlib import Path
import json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt,numpy as np
P=Path(__file__).parent
tags=['compact-staff','pruned75-staff','strict75','terrace75-normal','terrace75-power','terrace75-water','compact-targeted','pruned100-staff','terrace100-normal']
labels=['Compact 75%','Pruned 75%','Strict 1.5m 75%','Terrace 3m 75%','Terrace power 75%','Terrace water 75%','Compact 100%','Pruned 100%','Terrace 100%']
rows=[json.loads((P/(t+'-summary.json')).read_text()) for t in tags]
fig,(a,b,c)=plt.subplots(1,3,figsize=(15,6),gridspec_kw={'width_ratios':[2,1.1,1.4]});y=np.arange(len(rows));left=np.zeros(len(rows))
for k,label,color in [('home_returned','Home returned','#4d9078'),('out_no_path','No path','#bb4c4c'),('out_facility_queue','Facility queue','#dba45b'),('return_edge_queue','Return queue','#707fb4'),('activity_end','Still active','#805f98')]:
 v=np.array([r['totals'].get(k,0) for r in rows]);a.barh(y,v,left=left,label=label,color=color);left+=v
a.set_yticks(y,labels);a.invert_yaxis();a.set_xlim(0,7414);a.set_xlabel('7,414 fixed daily tours');a.legend(loc='lower left',bbox_to_anchor=(0,-.22),ncol=3,fontsize=8)
for i,r in enumerate(rows):a.text(r['totals']['home_returned']-90,i,f"{r['totals']['home_returned']:,}",va='center',ha='right',color='white',fontsize=8)
b.barh(y,[r['staff_workers'] for r in rows],color='#d4d9df',label='Assigned')
b.barh(y,[r['staff_arrived'] for r in rows],color='#90a8bd',label='Reached')
b.barh(y,[r['staff_full_work_span'] for r in rows],color='#315a85',label='On time');b.set_yticks(y,[]);b.invert_yaxis();b.set_xlabel('Staff persons');b.legend(loc='lower left',bbox_to_anchor=(0,-.22),fontsize=8)
for h,col in [('N18-U04','#3c8c83'),('N21-U05','#879dcc')]:
 x=[next(sum(q['staff_gate_ticks'].values())/12 for q in r['rows'] if q['hub_id']==h) for r in rows]
 c.barh(y+(-.16 if h=='N18-U04' else .16),x,height=.28,color=col,label=h)
c.set_yticks(y,[]);c.invert_yaxis();c.set_xlabel('Staff-ready facility-minutes');c.legend(loc='lower left',bbox_to_anchor=(0,-.22),fontsize=8)
fig.suptitle('LIVS WORLD126 | Same-world clock: staff commute, finite terminals and utility gates',fontsize=14)
fig.text(.5,.02,'Conditional design replay only; buildings, upstream waiting space, actual labor and utility provision not certified.',ha='center',fontsize=9,color='#444444')
fig.subplots_adjust(left=.16,right=.98,top=.87,bottom=.22,wspace=.27);fig.savefig(P/'LIVS-WORLD126-daily-comparison.png',dpi=160)
