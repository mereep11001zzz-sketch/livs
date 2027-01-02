from model import *
lock()
rows=[];topo=[];profile=[];known_ellipse=[];anchor=[]
for name in CASES:
 print(name,flush=True)
 b0,b1,S,beta=CASES[name]
 for n in (24,48,96,192):
  z=mesh(name,n)
  for conn in (4,8):
   lab,roots=watershed(z,conn)
   assert len(roots)==2,(name,n,conn,roots)
   # independent left/right divide; label order based on root x
   order=np.argsort(roots%n);mapping=np.empty_like(order);mapping[order]=np.arange(2);lab=mapping[lab];roots=roots[order]
   expected=np.broadcast_to(np.arange(n)>=n//2,(n,n));mismatch=int(np.count_nonzero(lab!=expected))
   fs=shared_sections(lab,z);fknown=shared_sections(lab,z,name)
   assert len(fs)==len(fknown)==1
   f=fs[(0,1)];fk=fknown[(0,1)]
   topo.append(dict(terrain=name,n=n,connectivity=f'D{conn}',basins=len(roots),root_cell_ids=roots.tolist(),watershed_mismatch=mismatch,interface_edges=len(f),interface_width_m=float(f[:,1].sum()),raster_sill_m=float(f[:,0].min()),known_face_sill_m=float(fk[:,0].min()),continuous_sill_m=S,actual_qualified=False))
   for left in (0,1):
    bb=[b0,b1][left];a=z[lab==left];areas=A/(n*n)
    for h in (bb+.01,bb+.1,S-.01,S,S+.5,S+2):
     if h<=bb:continue
     v=float(np.maximum(h-a,0).sum()*areas);known=v_exact(name,left,h)
     rows.append(dict(terrain=name,n=n,connectivity=f'D{conn}',basin=left,stage_m=h,known_volume_m3=known,raster_volume_m3=v,relative_error=abs(v-known)/max(1.,known),actual_qualified=False))
   for lo,hi in [(S-.1,S-.05),(S-.05,S+.01),(S-.1,S+.2),(S+.05,S+.2),(S+.2,S+1)]:
    ref=q_exact(name,hi,lo);calc=lambda arr:float(K*np.sum(arr[:,1]*np.maximum(hi-np.maximum(lo,arr[:,0]),0.)**1.5))
    profile.append(dict(terrain=name,n=n,connectivity=f'D{conn}',downstream=lo,upstream=hi,known_flow_m3_s=ref,raster_face_flow_m3_s=calc(f),known_midpoint_face_flow_m3_s=calc(fk),raster_abs_error=abs(calc(f)-ref),known_midpoint_abs_error=abs(calc(fk)-ref),actual_qualified=False))
 for side,bb in enumerate((b0,b1)):
  alpha=(S-bb)/.25**2
  for d in np.linspace(.01,.9*min(S-bb,beta*.25),5):
   ref=A*np.pi*d*d/(2*np.sqrt(alpha*beta));got=v_exact(name,side,bb+d)
   assert abs(ref-got)<1e-8
   known_ellipse.append(dict(terrain=name,basin=side,depth_m=d,analytic_volume_m3=ref,quadrature_volume_m3=got,absolute_error_m3=abs(ref-got),passed=True))
write('BASIN-TOPOLOGY.tsv',topo);write('BASIN-CAPACITY.tsv',rows);write('BASIN-SADDLE-FLOW.tsv',profile);write('ELLIPSE-VOLUME-CONTROLS.tsv',known_ellipse)
# R15 hidden depression known synthetic input on one cell, vs same observed center/edge plane.
# R15 formula has 4 internal depressions. Closed plateau regions need actual topology, not a common water level.
for n in (24,48,96,192):
 u=(np.arange(n)+.5)/n;x,y=np.meshgrid(u,u)
 for name,z in [('hidden_depressions',10-.3*x-3*np.sin(2*np.pi*x)**2*np.sin(2*np.pi*y)**2),('same_anchor_plane',10-.3*x)]:
  for conn in (4,8):
   lab,roots=watershed(z,conn);fs=shared_sections(lab,z)
   anchor.append(dict(terrain=name,n=n,connectivity=f'D{conn}',basins=len(roots),minima_m=[float(z.flat[k]) for k in roots],shared_basin_pairs=len(fs),minimum_raster_saddle_m=min([float(x[:,0].min()) for x in fs.values()]) if fs else None,actual_qualified=False))
write('HIDDEN-TOPOLOGY.tsv',anchor)
