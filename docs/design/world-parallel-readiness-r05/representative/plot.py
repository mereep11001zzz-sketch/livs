import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import json,pathlib,numpy as np
D=pathlib.Path(__file__).resolve().parent;P=json.load(open(D/'PHYSICAL-CANDIDATES.json'));T=json.load(open(D/'TRAJECTORIES.json'))
f,ax=plt.subplots(2,2,figsize=(10,7))
for r in P['adult'][:2]:
 x=r['trials'][1:]; ax[0,0].plot([i['T_s'] for i in x],[i['min_COP_margin_m']*1000 for i in x],'o-',label=r['profile'])
 t=T[r['seat']];ax[0,1].plot(t['t_s'],t['normal_N'],label=r['profile'])
ax[0,0].axhline(0,color='k',ls='--');ax[0,0].set(xlabel='candidate rise duration (s)',ylabel='min COP margin (mm)',title='Foot-only necessary stability');ax[0,0].set_ylim(-100,30);ax[0,0].legend()
ax[0,1].axhline(0,color='k',ls='--');ax[0,1].set(xlabel='time (s)',ylabel='vertical reaction (N)',title='1s candidate point-mass force');ax[0,1].legend()
r=P['child'][0];ax[1,0].scatter([0],[0],label='old symmetric shift');a=r['hip_xyz'];ax[1,0].scatter([a[0]-.5],[a[2]],label='endpoint pelvis shift');ax[1,0].scatter([r['com_xyz'][0]-.5],[r['com_xyz'][2]],marker='x',label='endpoint COM');ax[1,0].axhspan(.0325,.1125,alpha=.2,label='stance lateral support range');ax[1,0].set(xlabel='forward coordinate from old ankle (m)',ylabel='lateral coordinate m',title='Child endpoint only (no path)');ax[1,0].legend(fontsize=8)
for m in [.02,.04,.06]:
 q=[r for r in P['utensil'] if r['mass_kg_proxy']==m and r['vertical_acceleration_m_s2_proxy']==3];ax[1,1].plot([r['mu_proxy'] for r in q],[r['required_normal_per_contact_N'] for r in q],'o-',label=f'{m*1000:.0f} g')
ax[1,1].set(xlabel='assumed friction coefficient',ylabel='ideal pinch normal/contact N',title='Grip sensitivity (not a grasp)');ax[1,1].legend()
f.suptitle('LIVS R05-C | Proxy necessary conditions only; no measured LIVS motion');f.tight_layout();f.savefig(D/'r05-body-physics.png',dpi=130)
