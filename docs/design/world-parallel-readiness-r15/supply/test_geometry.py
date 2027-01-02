from model import *
lock();rows=[];ar=[];hid=[]
for name in names:
 print(name,flush=True)
 z=sample(name,'truth',256);truth=levels(z);z2=levels(sample(name,'truth',512))
 # test 5 levels per cell across terrain/volume interval, independent 256→512 precision
 h=np.linspace(z2.min(axis=1),z2.max(axis=1)+1,7).T[:,1:];modes=['corner_fan','edge_fan','coons']
 for mode in modes:
  center,edge,shared=anchor_checks(name,mode)
  assert center<1e-12 and shared<1e-12
  if mode!='corner_fan': assert edge<1e-12
  ar.append(dict(terrain=name,mode=mode,center_max_error_m=center,observed_quarter_edge_max_error_m=edge,shared_complete_trace_error_m=shared,quarter_edges_required=(mode!='corner_fan'),actual_qualified=False))
  zc=levels(sample(name,mode,256))
  for k in range(h.shape[1]):
   Hh=h[:,k];v=volume_at(z2,Hh);vold=volume_at(truth,Hh);vc=volume_at(zc,Hh)
   wet=(z2<Hh[:,None]).mean(axis=1)*A;wetc=(zc<Hh[:,None]).mean(axis=1)*A
   for i in range(N):
    rows.append(dict(terrain=name,mode=mode,cell=i,stage_m=Hh[i],known_volume_m3=v[i],candidate_volume_m3=vc[i],known_refinement_error_m3=abs(vold[i]-v[i]),candidate_capacity_error_m3=abs(vc[i]-v[i]),known_wet_area_m2=wet[i],candidate_wet_area_m2=wetc[i],known_quadrature_samples=512**2,actual_qualified=False))
 # independent known planar fully wet volume at h=20 exactly using analytic mean.
 if name=='plane':assert np.max(abs(volume_at(z2,np.full(N,20))-A*(20-terrain(name,orig[:,0]+.5,orig[:,1]+.5))))<1e-8
 if name=='hidden_river':
  b,c=obs(name);b0,c0=obs('hidden_plane');assert np.array_equal(b,b0) and np.array_equal(c,c0)
  z0=levels(sample('hidden_plane','truth',512));hh=np.full(N,10.0);v=volume_at(z2,hh);v0=volume_at(z0,hh)
  hid=dict(same_observation=True,cells=N,stage_m=10,hidden_river_volume_m3=float(v.sum()),plane_volume_m3=float(v0.sum()),volume_difference_m3=float((v-v0).sum()),non_identifiable=True,actual_qualified=False)
write('STAGE-VOLUME-KNOWN.tsv',rows);write('ANCHOR-CHECKS.tsv',ar);dump('NON-IDENTIFIABILITY.json',hid)
summary=[]
for name in names:
 for mode in ('corner_fan','edge_fan','coons'):
  r=[x for x in rows if x['terrain']==name and x['mode']==mode]
  summary.append(dict(terrain=name,mode=mode,capacity_L1_scaled=sum(x['candidate_capacity_error_m3'] for x in r)/sum(x['known_volume_m3'] for x in r),wet_area_L1_scaled=sum(abs(x['candidate_wet_area_m2']-x['known_wet_area_m2']) for x in r)/sum(x['known_wet_area_m2'] for x in r),truth_refinement_L1_scaled=sum(x['known_refinement_error_m3'] for x in r)/sum(x['known_volume_m3'] for x in r),actual_qualified=False))
write('GEOMETRY-SUMMARY.tsv',summary)
