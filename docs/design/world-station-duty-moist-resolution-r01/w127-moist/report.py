from pathlib import Path
import numpy as np,json,hashlib,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).parent
base=json.loads((P/'w126-baseline-review.json').read_text())['moist_runs'][1]
rows=[dict(h=100,method='donor',dt=.03,net=-base['net_v_change_kg_per_m'],cond=base['condensation_kg_per_m'],evap=base['evaporation_kg_per_m'],conserved_relative=base['relative_total'],source='W126 fixed replay')]+[json.loads(p.read_text()) for p in sorted(P.glob('*-native-*.json'))]
initial=json.loads((P/'initial_diagnostic.json').read_text())
def row(method,h,dt):
    return next((r for r in rows if r['h']==h and r['method']==method and r['dt']==dt),None)
steps={};grids={}
for method in ['donor','muscl']:
    vv=[row(method,h,.06*h/200) for h in [200,100,50]]
    if all(vv):
        y=[r['net'] for r in vv];grids[method]=dict(net=y,coarse_diff=abs(y[1]-y[0]),fine_diff=abs(y[2]-y[1]),sign_consistent=all(np.sign(y)==np.sign(y[-1])),pass_convergence=bool(all(np.sign(y)==np.sign(y[-1])) and abs(y[2]-y[1])<.1*max(abs(y[-1]),1) and abs(y[2]-y[1])<abs(y[1]-y[0])))
for method in ['donor','muscl']:
    for h in [200,100,50]:
        a,b=row(method,h,.06*h/200),row(method,h,.03*h/200)
        if a and b:steps[f'{method}-{h}']=dict(h=h,method=method,net_base=a['net'],net_half=b['net'],abs_delta=abs(a['net']-b['net']))
valid=all(r['conserved_relative']<1e-12 for r in rows)
report=dict(runs=rows,grid=grids,timestep=steps,initial_projection=initial,conservation_pass=valid)
(P/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
fig,ax=plt.subplots(1,3,figsize=(14,4.8),layout='constrained')
for method,label,color in [('donor','Donor cell','#5086aa'),('muscl','Bounded MUSCL','#bf6952')]:
    vv=sorted([r for r in rows if r['method']==method and abs(r['dt']-.06*r['h']/200)<1e-8],key=lambda r:r['h'])
    if vv:
        h=[r['h'] for r in vv];ax[0].plot(h,[r['net'] for r in vv],'o-',label=label,color=color)
        ax[1].plot(h,[r['cond'] for r in vv],'o-',color=color,label=label+' condensation');ax[1].plot(h,[r['evap'] for r in vv],'s--',color=color,label=label+' evaporation')
for h,s in steps.items():ax[0].scatter(s['h'],s['net_half'],marker='x',color='black')
ax[0].axhline(0,color='grey',lw=.7)
ax[0].set_title('Net condensation (+) / evaporation (-)');ax[1].set_title('Gross phase residuals (not rainfall)')
ax[2].plot([r['h'] for r in initial],[r['native_minus_ref'] for r in initial],'o-',label='Native samples')
ax[2].plot([r['h'] for r in initial],[r['projected_minus_ref'] for r in initial],'s--',label='Conservative cell average')
ax[2].axhline(0,color='grey',lw=.7);ax[2].set_title('Initial vapor bias vs. 25 m')
for a in ax:
    a.set_xlabel('Grid spacing [m]');a.set_ylabel('kg per m depth');a.legend(fontsize=8);a.grid(alpha=.2);a.set_xticks([50,100,200])
fig.suptitle('LIVS WORLD127 • 14.4 s moist transport, phase diagnostics',fontsize=14)
fig.savefig(P/'LIVS-WORLD127-moist.png',dpi=160)
print(json.dumps({'grid':grids,'timestep':steps},indent=2))
