import pathlib,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
H=pathlib.Path(__file__).resolve().parent
fig,ax=plt.subplots(figsize=(13,7));ax.axis('off');ax.set_xlim(0,13);ax.set_ylim(0,7)
fig.patch.set_facecolor('#f4f7fb');ax.set_facecolor('#f4f7fb')
def box(x,y,w,h,title,detail,color):
 p=FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.12',facecolor=color,edgecolor='#32435f',lw=1.2);ax.add_patch(p)
 ax.text(x+w/2,y+h*.65,title,ha='center',va='center',fontsize=13,weight='bold',color='#13263f')
 ax.text(x+w/2,y+h*.29,detail,ha='center',va='center',fontsize=10,color='#243955')
def arrow(a,b):ax.annotate('',xy=b,xytext=a,arrowprops=dict(arrowstyle='->',lw=1.6,color='#344b69'))
ax.text(.4,6.55,'R20 E1 — Cooperative use, one physical outcome',fontsize=19,weight='bold',color='#13263f')
ax.text(.4,6.13,'CPU contract candidate | 325 prior + 78 new checks | explicit consent and actual evidence',fontsize=11,color='#344b69')
box(.5,4.65,2.6,1.02,'Actor 1','consent + grant/lease','#d6e9fc');box(.5,3.1,2.6,1.02,'Actor 2','consent + grant/lease','#d6e9fc')
box(4,3.85,3.2,1.12,'Shared baseline','one object / same pose','#d8eddf');arrow((3.1,5.13),(4,4.72));arrow((3.1,3.57),(4,4.15))
box(8,4.65,2.3,1.02,'Receipt 1','contact AND drive','#d8eddf');box(8,3.1,2.3,1.02,'Receipt 2','contact AND drive','#d8eddf');arrow((7.2,4.6),(8,5.13));arrow((7.2,4.1),(8,3.57))
box(10.9,3.85,1.75,1.12,'Outcome ×1','actual Δ ≥100 mm','#b7e4c5');arrow((10.3,5.13),(10.9,4.73));arrow((10.3,3.57),(10.9,4.15))
box(.5,1.14,3.6,1.1,'Refusal / missing consent','No shared drive permission','#fde2e2');box(4.7,1.14,3.6,1.1,'No drive / one receipt','No shared outcome','#fde2e2');box(8.9,1.14,3.6,1.1,'New session / handoff','Fresh pose + new IDs; no old credit','#fff0c9')
ax.text(.5,.47,'Scope: one benign fixture, authoritative CPU host. Not world-scale AI, full-body hand contact, or networking.',fontsize=10,color='#344b69')
fig.savefig(H/'R20-cooperative-authority.png',dpi=140,bbox_inches='tight');plt.close(fig)
