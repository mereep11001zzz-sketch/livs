import pathlib,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
H=pathlib.Path(__file__).resolve().parent;E=H.parent/'contract/evidence'
def load(n):return [x for x in (json.loads(l) for l in (E/(n+'23')/'trace.jsonl').read_text().splitlines()) if x['advanced']]
fig,ax=plt.subplots(2,3,figsize=(15,9));fig.patch.set_facecolor('#f4f7fb')
for k,n in enumerate(['general-open','general-blocked']):
 r=load(n);p=json.loads((E/(n+'23')/'plan-23001.json').read_text());a=ax[0,k];a.set_title(['Variable 1.4m beam: open','Same beam: observed detour'][k],weight='bold')
 for line in (E/(n+'23')/'fixture.txt').read_text().splitlines():
  t=line.split()
  if t and t[0]=='R':
   x,z,x1,z1=[int(q)/1000 for q in t[1:]];a.add_patch(Rectangle((x,z),x1-x,z1-z,fc='#726d78',alpha=.6));a.add_patch(Rectangle((x-.15,z-.15),x1-x+.3,z1-z+.3,fc='none',ec='#a55b56',ls=':',lw=1.2))
 a.add_patch(Rectangle((0,-.10),1.4,.2,fc='#8f7545',alpha=.7));a.plot([-.5,.2],[-.8,-.45],color='#d16c64',ls='--',lw=1,label='endpoint-only direct')
 for j,idx in enumerate([16,25]):
  color=['#346eb5','#e17c37'][j];a.plot([x['actual_state'][idx] for x in r],[x['actual_state'][idx+1] for x in r],color=color,lw=2,label=['Aya feet','Ren feet'][j]);a.scatter([r[-1]['actual_state'][idx]],[r[-1]['actual_state'][idx+1]],s=18,color=color)
 a.scatter([.2,1.2],[-.45,-.45],marker='x',s=50,color='#233141');a.set(xlim=(-.8,2.2),ylim=(-1.1,.23),xlabel='x (m)',ylabel='z (m)');a.set_aspect('equal');a.grid(alpha=.2)
a=ax[0,2];a.set_title('Closed corner: exact ±1mm',weight='bold');a.add_patch(Rectangle((0,0),100,100,fc='#b2a4ac',alpha=.55));
for d,color,lab in [(-1,'#398b6b','−1mm clear'),(0,'#bb4242','0mm touches: blocked'),(1,'#d68a24','+1mm enters: blocked')]:
 a.plot([-100,100],[100+d,-100+d],color=color,lw=1.7,label=lab)
a.scatter([0],[0],color='#222',s=20);a.set(xlim=(-8,10),ylim=(-8,10),xlabel='x (mm), corner detail',ylabel='z (mm)');a.set_aspect('equal');a.grid(alpha=.2);a.legend(fontsize=8,loc='upper right')
for k,n in enumerate(['general-open','weak-body']):
 r=load(n);a=ax[1,k];t=[x['tick'] for x in r];p=[x['actual_state'] for x in r];mg=55*9.81
 a.plot(t,[q[5] for q in p],color='#346eb5',label='Aya hand N',lw=1.5);a.plot(t,[q[45]-mg for q in p],color='#138050',label='leg above body weight N',lw=1.5);a.plot(t,[q[46] for q in p],color='#9a668f',label='bumper N, not Liv',lw=1.2);a.axvline(360,color='#555',ls=':',lw=1)
 b=a.twinx();b.plot(t,[q[43]*1000 for q in p],color='#b94737',ls='--',label='body sag mm');b.set_ylabel('body y offset (mm)',color='#b94737');b.set_ylim(-120,10);a.set_xlabel('physical tick');a.set_ylabel('support N');a.set_title(['Normal actual load transfer','Weak legs, same hand 49N: no credit'][k],weight='bold');a.grid(alpha=.2);a.legend(loc='upper left',fontsize=8)
a=ax[1,2]
for n,color,label in [('general-open','#138050','normal'),('general-blocked','#346eb5','detour'),('weak-body','#b94737','weak body'),('wide-reach','#9a668f','wide/reach')]:
 r=load(n);a.plot([x['tick'] for x in r],[x['sessions'][0]['progress'][0] for x in r],color=color,label=label,lw=1.5)
a.axhline(30,color='#555',ls=':',label='required30');a.set_title('Qualified synchronized streak',weight='bold');a.set_xlabel('physical tick');a.set_ylabel('consecutive ticks');a.grid(alpha=.2);a.legend(fontsize=8)
fig.suptitle('R23 — Actual body-to-ground transfer, variable geometry, and exact corner LOS',fontsize=17,weight='bold')
fig.tight_layout(rect=[0,.02,1,.94]);fig.savefig(H/'R23-body-load-and-los.png',dpi=130,bbox_inches='tight')
