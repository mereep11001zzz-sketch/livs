import pathlib,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
H=pathlib.Path(__file__).resolve().parent;P=H.parent/'contract/evidence'
def data(s):
 r=[json.loads(x) for x in (P/(s+'21')/'trace.jsonl').read_text().splitlines()];r=[x for x in r if x['advanced']]
 return [x['tick'] for x in r],[[x['actual_state'][i] for x in r] for i in (5,6,7,8)], [x['sessions'][-1]['progress'][0] for x in r],[x['sessions'][-1]['progress'][2] for x in r]
fig,ax=plt.subplots(3,2,figsize=(13,10),sharex='col');fig.patch.set_facecolor('#f4f7fb')
cases=[('support-normal','50/90 N — both consent'),('support-swapped','90/50 N — same total, wrong geometry'),('support-withdraw-left','Physical withdrawal: prior history retained'),('support-revoke','Consent withdrawal: both capacities denied'),('support-late-recovery','Actual regrasp and settle (new session)'),('support-staggered','Staggered support: no synchronous credit')]
for a,(name,title) in zip(ax.flat,cases):
 t,f,st,total=data(name);a.plot(t,f[0],label='Aya support N',color='#3778bd',lw=1.3);a.plot(t,f[1],label='Ren support N',color='#de7a2a',lw=1.3);a.plot(t,[x+y for x,y in zip(f[2],f[3])],label='Bench, not a Liv',color='#9c658f',lw=1.,alpha=.85)
 b=a.twinx();b.plot(t,st,label='Consecutive q. ticks',color='#1a8c55',lw=1.5);b.plot(t,total,label='Cumulative q. ticks',color='#1a8c55',lw=1.,ls='--');b.axhline(30,color='#55866a',ls=':',lw=.8);b.set_ylim(0,max(220,max(st)+5));b.set_ylabel('qualified ticks',fontsize=8,color='#1a8c55');a.set_title(title,fontsize=11,weight='bold');a.set_ylabel('force N (symlog)');a.set_yscale('symlog',linthresh=130);a.set_ylim(0,max(130,max(x+y for x,y in zip(f[2],f[3]))*1.08+10));a.grid(alpha=.2)
 if name in ('support-withdraw-left','support-revoke','support-late-recovery'):a.axvline(180,color='#555',ls=':',lw=1)
 if name=='support-late-recovery':a.axvline(420,color='#777',ls=':',lw=1)
for a in ax[-1]:a.set_xlabel('physical tick (60 Hz)')
h1,l1=ax[0,0].get_legend_handles_labels();h2,l2=fig.axes[6].get_legend_handles_labels();fig.legend(h1+h2,l1+l2,loc='lower center',ncol=5,fontsize=9)
fig.suptitle('R21 — Synchronized support authority and actual vertical reactions',fontsize=17,weight='bold')
fig.tight_layout(rect=[0,.055,1,.95]);fig.savefig(H/'R21-synchronized-support.png',dpi=135,bbox_inches='tight')
