import pathlib,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
H=pathlib.Path(__file__).resolve().parent;E=H.parent/'contract/evidence'
def load(n):return [x for x in (json.loads(l) for l in (E/(n+'22')/'trace.jsonl').read_text().splitlines()) if x['advanced']]
fig,ax=plt.subplots(2,3,figsize=(15,8));fig.patch.set_facecolor('#f4f7fb')
cs=[('heldout-open','Open: observed direct-ish route'),('heldout-blocked','Visible obstacle: actual detour'),('heldout-hidden','Unobserved route: safe defer')]
for k,(n,title) in enumerate(cs):
 r=load(n);p=json.loads((E/(n+'22')/'plan-22001.json').read_text());a=ax[0,k];b=ax[1,k];a.set_title(title,weight='bold')
 for line in (E/(n+'22')/'fixture.txt').read_text().splitlines():
  t=line.split()
  if t and t[0]=='R':
   x,z,x1,z1=[int(q)/1000 for q in t[1:]];a.add_patch(Rectangle((x,z),x1-x,z1-z,fc='#726d78',alpha=.6));a.add_patch(Rectangle((x-.15,z-.15),x1-x+.3,z1-z+.3,fc='none',ec='#a55b56',ls=':',lw=1.2))
 a.add_patch(Rectangle((0,-.04),1,.08,fc='#8f7545',alpha=.7));a.plot([-.5,.15],[-.8,-.35],color='#d16c64',ls='--',lw=1,label='endpoint-only direct')
 for j,idx in enumerate([16,25]):
  color=['#346eb5','#e17c37'][j];a.plot([x['actual_state'][idx] for x in r],[x['actual_state'][idx+1] for x in r],color=color,lw=2,label=['Aya actual feet','Ren actual feet'][j]);a.scatter([r[-1]['actual_state'][idx]],[r[-1]['actual_state'][idx+1]],s=19,color=color,zorder=5);path=p['paths'][j]
  if path:a.plot([q[0]/1000 for q in path],[q[1]/1000 for q in path],color=color,ls=':',lw=2)
 a.scatter([.15,.95],[-.35,-.35],marker='x',s=50,color='#233141',label='candidate stance');a.set(xlim=(-.8,1.8),ylim=(-1.1,.18),xlabel='x (m)',ylabel='z (m)');a.set_aspect('equal');a.grid(alpha=.2)
 t=[x['tick'] for x in r];b.plot(t,[x['actual_state'][5] for x in r],color='#346eb5',label='Aya N');b.plot(t,[x['actual_state'][6] for x in r],color='#e17c37',label='Ren N');b.plot(t,[x['actual_state'][7]+x['actual_state'][8] for x in r],color='#9a668f',label='bench N',alpha=.8)
 c=b.twinx();c.plot(t,[x['sessions'][0]['progress'][0] for x in r],color='#138050',label='qualified streak');c.set_ylim(0,500);c.set_ylabel('qualified ticks',color='#138050');b.axvline(300,ls=':',color='#555');b.axvline(417,ls='--',color='#777');b.set_ylim(0,max(130,max(x['actual_state'][7]+x['actual_state'][8] for x in r)*1.05));b.set_xlabel('physical tick');b.set_ylabel('support N');b.grid(alpha=.2)
h,l=ax[0,0].get_legend_handles_labels();h2,l2=ax[1,0].get_legend_handles_labels();h3,l3=fig.axes[6].get_legend_handles_labels();fig.legend(h+h2+h3,l+l2+l3,loc='lower center',ncol=8,fontsize=8)
fig.suptitle('R22 — Same candidate points, observed route and real contact before support',fontsize=17,weight='bold')
fig.tight_layout(rect=[0,.06,1,.94]);fig.savefig(H/'R22-observed-approach-contact.png',dpi=130,bbox_inches='tight')
