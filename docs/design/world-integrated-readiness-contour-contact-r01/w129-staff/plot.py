import pathlib,json,collections
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
P=pathlib.Path(__file__).resolve().parent
d=json.load(open(P/'vacancy-ledger.json'));c=json.load(open(P/'source-audit.json'))
fig,axs=plt.subplots(1,3,figsize=(14,5),gridspec_kw={'width_ratios':[1,1.2,1.2]})
fig.suptitle('WORLD129 | Strict existing staff vs conditional vacancies (not people hired)',fontsize=15,weight='bold')
for i,h in enumerate(c['source']):
 q=h['statuses']; y=i
 axs[0].barh(y,q.get('source coverage would be degraded',0),color='#e97362',label='Source coverage lost' if i==0 else '')
 axs[0].barh(y,q.get('unreached, not proven spare',0),left=q.get('source coverage would be degraded',0),color='#9eabb2',label='Not reached / not spare' if i==1 else '')
axs[0].set_yticks([0,1],['N18','N21']);axs[0].invert_yaxis();axs[0].set_xlabel('Existing facility workers');axs[0].legend(fontsize=7,loc='lower right');axs[0].set_title('No confirmed transferable staff')
groups=collections.OrderedDict()
for r in d['rows']:
 key=(r['hub'],r['facility']);z=groups.setdefault(key,[0,0,0])
 z[0]+=r['headcount_30min_grid'];z[1]+=r['target_gap_person_min'];z[2]+=r['paid_person_minutes']
labels=['N18 work E','N18 work W','N18 school NE','N18 school SW','N21 school E']
x=np.arange(5)
axs[1].barh(x,[z[0] for z in groups.values()],color='#4f83cc')
axs[1].set_yticks(x,labels);axs[1].invert_yaxis();axs[1].set_title('Conditional shift slots\n64 openings, no IDs');axs[1].set_xlabel('Vacancy slots')
for y,z in zip(x,groups.values()):axs[1].text(z[0]+.15,y,str(z[0]),va='center',fontsize=10)
g=np.array([z[1] for z in groups.values()])/60; paid=np.array([z[2] for z in groups.values()])/60
axs[2].barh(x,g,color='#439e83',label='Required coverage')
axs[2].barh(x,paid-g,left=g,color='#ecc66e',label='Schedule surplus')
axs[2].set_yticks(x,labels);axs[2].invert_yaxis();axs[2].set_title('Qualified demand hours\n328.5 gap / 332 planned');axs[2].set_xlabel('Person-hours');axs[2].legend(fontsize=8)
for ax in axs:
 ax.grid(axis='x',alpha=.2);ax.set_axisbelow(True);ax.spines[['top','right']].set_visible(False)
fig.text(.5,.02,'Same 7,414 trips, 376 staff and original duties retained. Recruitment, consent and feasible routes remain unverified.',ha='center',fontsize=10)
fig.tight_layout(rect=[0,.07,1,.92]);fig.savefig(P/'LIVS-WORLD129-staff.png',dpi=155)
