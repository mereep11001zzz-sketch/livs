import pathlib,json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
D=pathlib.Path(__file__).parent;fig,axes=plt.subplots(4,1,figsize=(10,10),sharex=True)
for n in (120,240,480):
 f=D/(f'R21-robust-{n}.json' if n==240 else f'R21-corner-{n}.json')
 if not f.exists():continue
 r=json.load(open(f));t=0;T=[];hh=[]
 for ph in r['phases']:
  dt=ph['duration_s']/n;T.extend(t+dt*np.arange(1,1+len(ph['history'])));hh+=ph['history'];t+=ph['duration_s']
 j=r['edge_target'][0];other=[i for i in range(4) if i!=j];axes[0].plot(T,[h['q'][13] for h in hh],label=str(n)+' pitch');axes[0].plot(T,[h['q'][14] for h in hh],ls='--',label=str(n)+' roll');axes[1].plot(T,[h['actual_corner_gaps_m'][j]*1000 for h in hh],label=str(n));axes[2].plot(T,[min(h['actual_corner_gaps_m'][i] for i in other)*1000 for h in hh],label=str(n));axes[3].plot(T,[h['corner_forces'][8+j][1] for h in hh],label=str(n))
for a,l in zip(axes,['Pitch / roll (rad)','Loaded corner gap (mm)','Nearest unloaded gap (mm)','Single normal reaction (N)']):
 a.grid(alpha=.2);a.set_ylabel(l);a.legend(fontsize=8)
axes[-1].set_xlabel('Physical model time (s)');fig.suptitle('R21 / 15-DoF synthetic body, one 3D corner, finite force cap 12N');fig.tight_layout();fig.savefig(D/'r21-corner-trajectory.png',dpi=150)
n=480 if (D/'R21-corner-480.json').exists() else 120;r=json.load(open(D/f'R21-corner-{n}.json'));h=next(p for p in r['phases'] if p['name']=='hold')['history'][-1];q=np.array(h['q']);c,s=np.cos(q[13]),np.sin(q[13]);p,u=np.cos(q[14]),np.sin(q[14]);R=np.array([[c,-s,0],[s,c,0],[0,0,1]])@np.array([[1,0,0],[0,p,-u],[0,u,p]])
C=np.array(h['palm_center']);pts=np.array([[x,y,z] for x in [-.035,.035] for y in [-.02,.02] for z in [-.025,.025]])@R.T+C
faces=[[0,1,3,2],[4,5,7,6],[0,1,5,4],[2,3,7,6],[0,2,6,4],[1,3,7,5]]
fig=plt.figure(figsize=(8,6));ax=fig.add_subplot(111,projection='3d');V=pts[:,[0,2,1]];ax.add_collection3d(Poly3DCollection([V[f] for f in faces],facecolor='#f6a348',edgecolor='#7a4900',alpha=.5));gx,gz=np.meshgrid([.72,.87],[C[2]-.06,C[2]+.06]);ax.plot_surface(gx,gz,np.full_like(gx,.7),alpha=.25,color='#766053');P=np.array(h['corner_points'])[8:];F=np.array(h['corner_forces'])[8:]
for j in range(4):
 ax.scatter(P[j,0],P[j,2],P[j,1],c='red' if F[j,1]>.1 else 'black',s=30);ax.quiver(P[j,0],P[j,2],P[j,1],F[j,0]*.004,F[j,2]*.004,F[j,1]*.004,color='red')
ax.set_xlim(.72,.87);ax.set_ylim(C[2]-.06,C[2]+.06);ax.set_zlim(.69,.79);ax.set_xlabel('x (m)');ax.set_ylabel('z (m)');ax.set_zlabel('y (m)');ax.set_title(f'R21 {n}: 3D corner contacts, positive 0.15 kg palm\nPitch {q[13]:.4f} / roll {q[14]:.4f} rad, one {F[:,1].max():.5f} N normal');fig.tight_layout();fig.savefig(D/'r21-corner-pose.png',dpi=170)
