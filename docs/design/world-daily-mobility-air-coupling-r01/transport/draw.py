#!/usr/bin/env python3
import json,gzip
from pathlib import Path
from collections import defaultdict
import numpy as np
import matplotlib.pyplot as plt
P=Path('w123-transport')
s=json.load(open(P/'base-comparison-summary.json'))+json.load(open(P/'sensitivity-summary.json'))
ids=['N08-U01','N15-U01','N18-U04','N21-U05','N25-U02','N02-U05'];ref=['Japan','Libya','DR Congo','USA','Peru/Ecuador','Afghanistan/Iran']
scenes=['base','half_edge','half_facility','double_capacity','walk_only','low_demand','high_demand']
G=[]
extra=json.load(open(P/'additional-Hstrict-summary.json'))
for t in ['K5','Hstrict']:
 for sc in scenes:
  a=[x for x in s if x['terrain']==t and x['scenario']==sc];b=defaultdict(int)
  for x in a:
   for k,v in x['totals'].items():b[k]+=v
  G.append(dict(terrain=t,scenario=sc,totals=dict(b),mean_out_travel_minutes=b['out_travel_person_ticks']/12/b['out_admitted'],mean_facility_wait_minutes=b['facility_wait_person_ticks']/12/b['out_admitted'],max_single_city_peak_edge_queue=max(x['peak_edge_queue'] for x in a),max_single_city_peak_facility_queue=max(x['peak_facility_queue'] for x in a)))
(P/'global-summary.json').write_text(json.dumps(G,indent=2)+'\n')
fig,axes=plt.subplots(2,2,figsize=(13.8,9.2),layout='constrained')
fig.suptitle('LIVS WORLD123 | Paired daily tour test — six synthetic pilot districts',fontsize=17,fontweight='bold')
ax=axes[0,0];xx=np.arange(len(ids));w=.35
for i,t in enumerate(['K5','Hstrict']):
 a=[next(x for x in s if x['hub_id']==hid and x['terrain']==t and x['scenario']=='base') for hid in ids]
 yy=[100*x['totals']['home_returned']/x['totals']['requested_tours'] for x in a]
 ax.bar(xx+(i-.5)*w,yy,w,label=t,color=['#7891ab','#248b79'][i])
 for j,y in enumerate(yy):ax.text(j+(i-.5)*w,y+1.5,f'{y:.0f}%',ha='center',fontsize=6)
ax.set_xticks(xx,[a+'\n'+b for a,b in zip(ids,ref)],fontsize=8);ax.set_ylim(0,113);ax.set_ylabel('Returned home / planned tours (%)');ax.set_title('Same demand and mode mix: terrain changes only');ax.legend()
ax=axes[0,1];h=[next(x for x in G if x['terrain']=='Hstrict' and x['scenario']==sc) for sc in scenes[:5]]
extra_totals={k:sum(a['totals'].get(k,0) for a in extra) for k in extra[0]['totals']}
h.append({'totals':extra_totals})
parts=[('home_returned','Returned','#248b79'),('out_no_path','No geometric route','#c65358'),('out_facility_queue','Awaiting entry','#e0a551'),('activity_end','Still in activity','#7485a8')]
y=np.arange(len(h));left=np.zeros(len(h))
for k,label,color in parts:
 vals=np.array([x['totals'][k] for x in h]);ax.barh(y,vals,left=left,label=label,color=color);left+=vals
ax.set_yticks(y,['Base','Half edge cap.','Half facility cap.','Double capacities','All walk','17 added roles / all walk']);ax.invert_yaxis();ax.set_xlabel('Tours (7,414 requested each)');ax.set_title('Hstrict: increasing capacity cannot create a path');ax.legend(fontsize=8,loc='lower center',bbox_to_anchor=(.5,-.28),ncol=2)
ax=axes[1,0]
for i,t in enumerate(['K5','Hstrict']):
 h=[next(x for x in G if x['terrain']==t and x['scenario']==sc) for sc in ['low_demand','base','high_demand']]
 ax.plot([x['totals']['requested_tours'] for x in h],[x['totals']['home_returned'] for x in h],marker='o',label=t,color=['#7891ab','#248b79'][i])
ax.plot([5000,10000],[5000,10000],'--',color='gray',linewidth=1,label='All requests return');ax.set_xlabel('Planned tours, fixed base capacities');ax.set_ylabel('Returned home');ax.set_title('Demand sensitivity (exact synthetic cohort variants)');ax.legend()
ax=axes[1,1];h=[next(x for x in G if x['terrain']=='Hstrict' and x['scenario']==sc) for sc in scenes]
labels=['Base','Half edge','Half facility','Double caps','All walk','Low load','High load'];ax.bar(np.arange(len(h)),[x['mean_facility_wait_minutes'] for x in h],color=['#7891ab' if x['scenario']!='half_facility' else '#e0a551' for x in h]);ax.set_xticks(np.arange(len(h)),labels,rotation=25,ha='right');ax.set_ylabel('Mean gate wait, admitted persons (game min)');ax.set_title('Admission queue is distinct from road geometry')
fig.savefig(P/'LIVS-WORLD123-paired-tour-comparison.png',dpi=155);plt.close(fig)
