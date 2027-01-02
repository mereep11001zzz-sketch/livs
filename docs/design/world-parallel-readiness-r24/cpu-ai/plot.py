import pathlib,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
H=pathlib.Path(__file__).resolve().parent;E=H.parent/'contract/evidence'
def load(n):return [x for x in (json.loads(l) for l in (E/(n+'24')/'trace.jsonl').read_text().splitlines()) if x['advanced']]
fig,ax=plt.subplots(2,2,figsize=(13,8));fig.patch.set_facecolor('#f4f7fb')
colors={'main':'#346eb5','diagonal':'#d67c2b','interrupt':'#138050','withdraw':'#b94737','new-session':'#7851a9','weak':'#888'}
a=ax[0,0]
for n in ['main','diagonal','interrupt','withdraw','new-session','weak']:
 r=load(n);a.plot([x['actual_state'][64]*1000 for x in r],[x['actual_state'][65]*1000 for x in r],label=n,color=colors[n],lw=1.7,ls='--' if n in ('weak','withdraw') else '-');a.scatter([r[-1]['actual_state'][64]*1000],[r[-1]['actual_state'][65]*1000],s=22,color=colors[n])
a.set(xlabel='object x (mm)',ylabel='object z (mm)',title='Measured same-object displacement');a.legend(fontsize=8,ncol=2);a.grid(alpha=.2)
a=ax[0,1]
for n,col,ls,label in [('initial-interrupt','#b94737','--','initial coast overshoot; no result'),('interrupt','#138050','-','passive lower support, fresh route'),('main','#346eb5',':','main')]:
 r=load(n);a.plot([x['tick'] for x in r],[x['actual_state'][64]*1000 for x in r],color=col,ls=ls,label=label,lw=1.8)
a.axvspan(1120,1300,color='#aaa',alpha=.16,label='unknown route interval');a.axhline(400,color='#666',lw=.8);a.set(xlabel='physical tick',ylabel='object x (mm)',title='Interruption: initial failure preserved');a.grid(alpha=.2);a.legend(fontsize=8)
a=ax[1,0]
r=load('interrupt');t=[x['tick'] for x in r];a.plot(t,[x['actual_state'][5] for x in r],label='Aya vertical hand N',color='#346eb5');a.plot(t,[x['actual_state'][6] for x in r],label='Ren vertical hand N',color='#d67c2b');a.plot(t,[x['actual_state'][7]+x['actual_state'][8] for x in r],label='lower plane N (not Liv)',color='#997399');a.plot(t,[x['actual_state'][68]+x['actual_state'][70] for x in r],label='actual horizontal hand Fx N',color='#138050',lw=.9);a.axvspan(1120,1300,color='#aaa',alpha=.12);a.set(xlabel='physical tick',ylabel='actual force (N)',title='Unknown route: passive lower support');a.grid(alpha=.2);a.legend(fontsize=8)
a=ax[1,1]
for n in ['main','diagonal','interrupt','withdraw','weak','new-session']:
 r=load(n);a.plot([x['tick'] for x in r],[x['sessions'][-1]['group'][12] for x in r],label=n,color=colors[n],ls='--' if n in ('weak','withdraw') else '-')
a.axhline(30,color='#666',ls=':',lw=1,label='required 30');a.set(xlabel='physical tick',ylabel='current settled qualifying ticks',title='Separate actual moving and goal-settle authority');a.grid(alpha=.2);a.legend(fontsize=8,ncol=2)
fig.suptitle('R24 — Measured collaborative transport, route interruption, fresh support evidence',fontsize=16,weight='bold');fig.tight_layout(rect=[0,.02,1,.94]);fig.savefig(H/'R24-carry-load-and-redecision.png',dpi=130,bbox_inches='tight')
