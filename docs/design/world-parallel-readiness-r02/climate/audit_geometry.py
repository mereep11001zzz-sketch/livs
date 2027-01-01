from run import geometry,C,unit,rotate
from pathlib import Path
import json,numpy as np
P=Path(__file__).resolve().parent
r=geometry(3,C['world_radii_m'][0]);p=r['p'];a,b=r['a'],r['b'];A=r['A'];B=r['B'];R=r['R']
axis=unit(np.array([.3,.86,-.42]));w=unit(np.array([-.05,.04,1.]))
normal=unit(p[b]-p[a]);ri=(r['q0']+r['q1'])*np.tan(r['theta'][:,None]/2)
flux=R*R*np.sum(np.cross(axis,ri)*normal,axis=1)
lng=np.arctan2(p[:,1],p[:,0]); seam=np.where(abs(lng[a]-lng[b])>np.pi)[0]
pole=np.where((abs(p[a,2])>.9)|(abs(p[b,2])>.9))[0]
tt=np.linspace(0,2*np.pi,1001); path=np.stack([rotate(w[None,:],axis,t)[0] for t in tt])
jump=np.where(abs(np.diff(np.arctan2(path[:,1],path[:,0])))>np.pi)[0]
assert len(jump)>0
out={'world_radius_m':R,'refinement_level':3,'path_max_lat_deg':float(np.degrees(np.arcsin(path[:,2])).max()),'path_min_lat_deg':float(np.degrees(np.arcsin(path[:,2])).min()),'path_dateline_crossings':len(jump),'seam_edge_count':len(seam),'pole_edge_count':len(pole),'baseline_divergence_linf':float(np.max(abs((B@flux)/A))),'controls':[]}
# Omit all seam or polar transport; divergence of the prescribed incompressible flow must fail.
for key,idx in [('seam',seam),('pole',pole)]:
    f=flux.copy();f[idx]=0;div=float(np.max(abs((B@f)/A)))
    # new audit checks use pre-fixed uniform conservation tolerance, one sixth radian short step
    out['controls'].append(dict(name='missing-'+key+'-faces',omitted_edges=len(idx),uniform_first_step_linf=div/6,detected=bool(div/6>C['gates']['tracer_uniform_linf'])))
assert all(c['detected'] for c in out['controls'])
(P/'GEOMETRY-CONTROLS.json').write_text(json.dumps(out,indent=2)+'\n')
print(out)
