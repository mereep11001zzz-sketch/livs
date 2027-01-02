import pathlib,json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=pathlib.Path(__file__).parent;fig,ax=plt.subplots(3,1,figsize=(10,9),sharex=True)
for n in (120,240,480):
 f=D/f'R22-far-{n}.json'
 if not f.exists():continue
 r=json.load(open(f));t=0;T=[];h=[]
 for ph in r['phases']:
  dt=ph['duration_s']/n;T.extend(t+dt*np.arange(1,1+len(ph['history'])));h+=ph['history'];t+=ph['duration_s']
 ax[0].plot(T,[x['q'][2]*1000 for x in h],label=str(n));ax[1].plot(T,[x['alignment_error_xz_m']*1000 for x in h],label=str(n));ax[2].plot(T,[x['forces'][2][1] for x in h],label=str(n))
for a,l in zip(ax,['Pelvis z (mm)','World corner xz error (mm)','Palm normal force (N)']):
 a.set_ylabel(l);a.grid(alpha=.2);a.legend()
ax[1].axhline(1,color='red',ls='--',label='hold limit');ax[-1].set_xlabel('Physical model time (s)');fig.suptitle('R22 far point: fixed target (0.855,0.700,0.415)m');fig.tight_layout();fig.savefig(D/'r22-fixed-point-time.png',dpi=150)
fig=plt.figure(figsize=(10,7));ax=fig.add_subplot(111,projection='3d');gx,gz=np.meshgrid([.70,1.0],[.32,.60]);ax.plot_surface(gx,gz,np.full_like(gx,.7),alpha=.14,color='tan')
for case in ('far','near','lateral-limit','low-cap','wrong-corner'):
 p=D/f'R22-{case}-120.json'
 if not p.exists():continue
 r=json.load(open(p));h=[h for ph in r['phases'] for h in ph['history']];xyz=np.array([a['actual_corner_point_m'] for a in h]);P=r['target_point_m'];ax.plot(xyz[:,0],xyz[:,2],xyz[:,1],label=case+(' / complete' if r['completed'] else ' / rejected'));ax.scatter(P[0],P[2],P[1],marker='x',s=50)
ax.set_xlabel('World x (m)');ax.set_ylabel('World z (m)');ax.set_zlabel('World y (m)');ax.set_title('R22 actual accepted world-corner trajectories; targets marked x');ax.legend(fontsize=8);fig.tight_layout();fig.savefig(D/'r22-point-paths.png',dpi=170)
