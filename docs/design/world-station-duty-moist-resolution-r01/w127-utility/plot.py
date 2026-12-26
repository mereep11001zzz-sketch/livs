import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path
P=Path('w127-utility')
a,b,c=[json.load(open(P/x/'metrics.json')) for x in ['baseline','flow-expanded','high-lighting']]
hs=['N18-U04','N21-U05','N25-U02']
cols=['#6796c0','#2d947f','#ef9c50']
f=plt.figure(figsize=(13.4,8),layout='constrained',facecolor='#f7f9fc')
gs=f.add_gridspec(2,3,height_ratios=[1.2,1])
for i,h in enumerate(hs):
 ax=f.add_subplot(gs[0,i])
 vals=[next(r for r in d if r['scenario']=='normal' and r['hub']==h) for d in [a,b,c]]
 cap=vals[0]['source_capacity_kw'];peak=[r['peak_draw_kw'] for r in vals]
 ax.bar([0,1,2],peak,color=cols,width=.65)
 ax.axhline(cap,color='#273553',ls='--',label='Fixed source capacity')
 ax.text(1,cap*1.012,f'{cap:.2f} kW reserved',ha='center',color='#273553',fontsize=10)
 ax.set_ylim(0,cap*1.17);ax.set_xticks([0,1,2],['W126','+10 W/m²','+30 W/m²']);ax.set_title(h)
 for j,v in enumerate(peak):
  near=v>cap*.94;ax.text(j,v-cap*.04 if near else v+cap*.015,f'{v:.2f}',ha='center',fontsize=10,va='top' if near else 'bottom',color='white' if near else 'black')
 if i==0:ax.set_ylabel('Peak source draw (kW)')
 ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',alpha=.15)
ax=f.add_subplot(gs[1,:2]);x=np.arange(len(hs));norm=[next(r for r in b if r['scenario']=='normal' and r['hub']==h)['source_kwh_delta'] for h in hs];stress=[next(r for r in c if r['scenario']=='normal' and r['hub']==h)['source_kwh_delta'] for h in hs]
ax.bar(x-.18,norm,.36,label='10 W/m²',color=cols[1]);ax.bar(x+.18,stress,.36,label='30 W/m²',color=cols[2]);ax.set_xticks(x,hs);ax.set_ylabel('Extra reserved electricity (kWh/day)');ax.legend(frameon=False);ax.set_title('Normal supply: unchanged lift/facility windows')
for j,(v,w) in enumerate(zip(norm,stress)):ax.text(j-.18,v+3,f'{v:.1f}',ha='center');ax.text(j+.18,w+3,f'{w:.1f}',ha='center')
ax.set_ylim(0,max(stress)*1.18);ax.spines[['top','right']].set_visible(False)
ax=f.add_subplot(gs[1,2]);loss10=[-next(r for r in b if r['scenario']=='constrained' and r['hub']==h)['facility_delta'] for h in hs];loss30=[-next(r for r in c if r['scenario']=='constrained' and r['hub']==h)['facility_delta'] for h in hs]
ax.bar(x-.18,loss10,.36,color=cols[1]);ax.bar(x+.18,loss30,.36,color=cols[2]);ax.set_xticks(x,hs,rotation=15);ax.set_ylim(0,75);ax.set_ylabel('Facility-minute loss vs. W126');ax.set_title('45% power / 40% water stress');ax.spines[['top','right']].set_visible(False)
f.suptitle('LIVS WORLD127 | Expanded terminals, fixed supply reservations\nConditional peak-load simulation • additional lighting assumptions only',fontsize=17,weight='bold',color='#203651')
f.savefig(P/'LIVS-WORLD127-fixed-utility.png',dpi=165)
