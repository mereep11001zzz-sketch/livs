"""W119 wider & bounded 4-neighbor path/deck screen. No engineering feasibility claim."""
import numpy as np, pathlib,sys,json,subprocess,hashlib
from scipy.ndimage import distance_transform_edt
p=pathlib.Path(sys.argv[1]);base=pathlib.Path(sys.argv[2]);zpath=pathlib.Path(sys.argv[3]);work=pathlib.Path(sys.argv[4]);work.mkdir(exist_ok=True)
z=np.fromfile(zpath,'<i2');L=np.fromfile(base/'terrain-base/D-land.bin','u1').astype(bool);T=np.load(pathlib.Path('w119-transport/inputs/territorial-allocation-candidate.npz'))['territorial_index_candidate'].ravel()
acc=np.fromfile(pathlib.Path(sys.argv[5]+'-acc.bin'),'<i4');spill=np.fromfile(pathlib.Path(sys.argv[5]+'-spill.bin'),'<i4')
def km(x,y):
 x=np.asarray(x);y=np.asarray(y);r,c=np.divmod(x,3000);rr,cc=np.divmod(y,3000);lat=np.arcsin(1-2*(r+.5)/1500);lt=np.arcsin(1-2*(rr+.5)/1500)
 return 2500*np.arcsin(np.clip(np.sqrt(np.sin((lt-lat)/2)**2+np.cos(lat)*np.cos(lt)*np.sin((cc-c)*np.pi/3000)**2),0,1))
exe=work/'bounded';subprocess.run(['g++','-std=c++17','-O3',str(p.parent/'bounded.cpp'),'-o',str(exe)],check=True)
pilots=json.load(open(p/'pilots.json'));limits={x['route_id']:x for x in json.load(open(p/'endpoint-structural-limits.json'))['rows']}
rows=[]
for pilot in pilots:
 rid=pilot['route_id']
 if pilot['comparisons']['H']['reroutes']['6_water1'] is not None:continue
 old=np.array(pilot['original_path_cells']);areas=set(T[old]);r,c=np.divmod(old,3000);groups=[]
 eps=limits[rid]['endpoint_local_exits']
 # necessary continuous deck condition for endpoints; beyond local reroute bounds cannot repair it.
 for bound in [0,50,100,200]:
  for limit in [6,12]:
   info=[]
   for q in eps:
    c0=q['cell_id'];values=[]
    for v in q['land_neighbors']:
     if not v['prior_route_owner_allowed']:continue
     ci=v['neighbor_cell'];need=max(0,abs(int(z[c0])-int(z[ci]))-10*limit*float(km(c0,ci)))
     values.append(need)
    info.append(min(values) if values else None)
   groups.append({'offset_bound_m':bound,'grade_bound_pct':limit,'min_required_adjacent_deviation_from_ground_m':info,'continuous_first_edge_necessary_condition_pass':all(v is not None and v<=bound+1e-9 for v in info)})
 # Run graph state search only if continuous first-edge screen doesn't prove infeasibility.
 results=[]
 for cand in groups:
  B=cand['offset_bound_m'];G=cand['grade_bound_pct']
  if not cand['continuous_first_edge_necessary_condition_pass']:
   results.append({**cand,'buffers_cells':[60,90],'search_state':'exactly blocked by fixed endpoint first edge for any route width (continuous height bound); wider search cannot overcome'})
   continue
  # Sensitivity only, not approved engineering. Augment graph with deck heights in 50m interval.
  for buffer in [60,90]:
   r,c=np.divmod(old,3000);r0=max(0,int(r.min())-buffer);r1=min(1500,int(r.max())+buffer+1);c0=max(0,int(c.min())-buffer);c1=min(3000,int(c.max())+buffer+1);w=c1-c0;h=r1-r0
   ids=(np.arange(r0,r1)[:,None]*3000+np.arange(c0,c1)[None,:]).ravel();d=np.ones((h,w),bool);d[r-r0,c-c0]=False
   mask=((distance_transform_edt(d)<=buffer)&L[ids].reshape(h,w)&np.isin(T[ids],list(areas)).reshape(h,w)).ravel()
   wet=((spill[ids]>z[ids]).astype(np.uint8)+2*(acc[ids]>=1000).astype(np.uint8))
   zz=z[ids];pre=work/'trial';zz.tofile(str(pre)+'-z.bin');mask.astype(np.uint8).tofile(str(pre)+'-mask.bin');wet.tofile(str(pre)+'-wet.bin')
   def loc(c):rr,cc=divmod(int(c),3000);return (rr-r0)*w+cc-c0
   f=work/'result.bin';f.unlink(missing_ok=True)
   proc=subprocess.run([str(exe),str(pre),str(f),str(h),str(w),str(r0),str(loc(old[0])),str(loc(old[-1])),str(B),str(G)],check=True,capture_output=True,text=True)
   ret={**cand,'buffer_cells':buffer,'deck_state_step_m':50,'crop':[r0,r1,c0,c1],'search_result':proc.stdout.strip()}
   if proc.stdout.startswith('YES'):
    a=np.fromfile(f,'<i4');n=int(a[0]);path=ids[a[1:1+n]];off=a[1+n:];assert len(off)==n and path[0]==old[0] and path[-1]==old[-1] and off[0]==0 and off[-1]==0 and abs(off).max()<=B and L[path].all() and set(T[path])<=areas
    rr,cc=np.divmod(path,3000);assert np.all(abs(np.diff(rr))+abs(np.diff(cc))==1)
    distance=km(path[:-1],path[1:]);deck=z[path].astype(float)+off;grade=abs(np.diff(deck))/(10*distance)
    assert grade.max(initial=0)<=G+1e-8
    ret.update({'path_cells':path.tolist(),'deck_offset_m':off.tolist(),'max_deck_grade_pct':float(grade.max()),'distance_km':float(distance.sum()),'max_terrain_grade_pct':float((abs(np.diff(z[path].astype(float)))/(10*distance)).max()),'repeated_projection_cells':int(len(path)-len(set(path))),'profile_below_positive_diagnostic_spill_cells':int(((spill[path]>z[path])&(spill[path]>deck)).sum()),'max_abs_offset_m':int(abs(off).max()),'max_positive_offset_m':int(max(0,off.max())),'max_negative_offset_m':int(max(0,(-off).max())),'border_transitions':int(np.count_nonzero(np.diff(T[path])))})
   results.append(ret);print(rid,B,G,buffer,proc.stdout.strip(),flush=True)
 rows.append({'route_id':rid,'from_hub':pilot['from_hub'],'to_hub':pilot['to_hub'],'original_cells':old.tolist(),'old_candidate_owner_codes':sorted(set(map(int,T[old]))),'necessary_screen_and_search':results})
(p/'wider-bounded-review.json').write_text(json.dumps({'source_height_sha256':hashlib.sha256(z.tobytes()).hexdigest(),'scope':'60/90-cell corridor width. Bounds 0,50,100,200m illustrative, not approved structures; exact endpoint first-edge proof for failed bounds. For other tests 50m discrete profile states, no proof of nonexistence for continuous level or subgrid. Repeated cell projections require separate detailed geometry; no bridge or tunnel modeled.', 'rows':rows},indent=2))
