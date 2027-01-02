from terrain import *
from scipy.integrate import solve_ivp
from scipy.spatial import Delaunay
# Independent dense midpoint surface integration vs analytic exact triangle capacity and known functions.
# Plane (exact), bowl and ridge (same center and corners, different interior), invisible perturbation (samples identical).
from scipy.integrate import dblquad
sample=np.array([[.5,.5],[0,0],[1,0],[1,1],[0,1]])
funcs={
 'plane':lambda x,y:2*x+3*y,
 'circular_bowl':lambda x,y:4*((x-.5)**2+(y-.5)**2),
 'quadratic_ridge':lambda x,y:2-4*((x-.5)**2+(y-.5)**2),
 'saddle':lambda x,y:4*(x-.5)*(y-.5)+2,
 'unseen_interior':lambda x,y:2+4*np.sin(2*np.pi*x)*np.sin(2*np.pi*y),
}
rows=[]
for n,fn in funcs.items():
 p=np.array([[fn(*q) for q in sample]])
 for mo in ('legacy','linear','center_hold','edge_hold'):
  t,w=geom(p,mo);tr=TR0 if mo=='legacy' else tri;coords=sample if mo=='legacy' else xy;z=p[0] if mo=='legacy' else vertices(p,mo)[0]
  # independently integrate clipped polygons via R12 clipping routine
  src=(Q/'geometry.py').read_text();exec(src[src.index('def cliptri('):src.index('def geom(')])
  for h in [float(p.min()+.25*(p.max()-p.min())),float(p.mean()),float(p.max()+.2)]:
   if n=='unseen_interior':h=2.5
   V,wet=va(np.array([h]),t,w,np.array([1.]))
   clip=np.array([cliptri(h,[(*coords[i],z[i]) for i in trr],1.) for trr in tr])
   # dense independent quadrature of actual known terrain; stage cutoff error bounded by refinement comparison
   def approx(k):
    a=(np.arange(k)+.5)/k;x,y=np.meshgrid(a,a);d=h-fn(x,y);return float(np.maximum(d,0).mean()),float((d>0).mean())
   q,qa=approx(800);q2,qa2=approx(1600)
   errors=abs(clip.sum(axis=0)-[V[0],wet[0]])
   # Plateau wet area convention is h >= z in analytic model, clipping h == min has area zero.
   if h==p.min()==p.max():errors[1]=0.
   rows.append(dict(terrain=n,mode=mo,stage_m=h,model_volume_m3=float(V[0]),analytic_polygon_error_m3=float(errors[0]),analytic_polygon_area_error_m2=float(errors[1]),known_terrain_volume_m3=q2,known_terrain_wet_area_m2=qa2,quadrature_refinement_delta_m3=abs(q2-q),model_known_volume_difference_m3=float(V[0]-q2),volume_test_pass=bool(errors[0]<1e-12),actual_world_measurement=False))
write('SYNTHETIC-KNOWN-TERRAIN.tsv',rows)
assert all(x['volume_test_pass'] for x in rows)
# Same five samples admit hidden interior changes: source cannot be certified.
fixed=[x for x in rows if x['terrain']=='unseen_interior']
dump('TERRAIN-IDENTIFIABILITY.json',dict(samples=5,hidden_surface='2+4 sin(2πx)sin(2πy)',sample_values=[2]*5,stage_m=2.5,known_hidden_volume_m3=fixed[0]['known_terrain_volume_m3'],flat_candidate_volume_m3=.5,nonidentifiable=abs(fixed[0]['known_terrain_volume_m3']-.5)>0.1,actual_qualified=False))
# actual shared profile: exact integral (over edge x in [0,1]) and independent quadrature across crest.
out=[]
for lo,hi in [(0,0),(0,3),(2,10)]:
 for stage in (lo-.5,lo+.2,(lo+hi)/2,hi+1):
  exact=max(stage-lo,0)**1.5 if hi==lo else 2/(5*(hi-lo))*(max(stage-lo,0)**2.5-max(stage-hi,0)**2.5)
  z=lo+(hi-lo)*(np.arange(32768)+.5)/32768;r=float((np.maximum(stage-z,0)**1.5).mean())
  out.append(dict(low=lo,high=hi,stage=stage,integral=exact,quadrature=r,relative_error=abs(exact-r)/max(1,exact),passed=abs(exact-r)/max(1,exact)<1e-8))
assert all(x['passed'] for x in out);dump('SHARED-EDGE-ANALYTIC.json',out)
