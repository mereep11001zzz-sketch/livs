B=ROOT/'w138-body'
if (B/'results.json').exists():
 br=read(B/'results.json');L=np.load(ROOT/'w137-body/candidate-L.npz')
 labels=L['label_grid'];orig=L['grid_origin_m'];step=float(L['step_m']);names=L['material_names'].tolist()
 # 5mm L cell centers, diagnostic projection only.
 x=orig[0]+(np.arange(labels.shape[0])+.5)*step;y=orig[1]+(np.arange(labels.shape[1])+.5)*step;zs=orig[2]+(np.arange(labels.shape[2])+.5)*step
 for fn in sorted(B.glob('candidate-*.npz')):
  z=np.load(fn);name=fn.stem.split('-')[-1];rec=br.get('candidates',{}).get(name)
  if rec is None:
   extra=B/(name+'-results.json')
   if extra.exists():
    q=read(extra);rec=q.get('candidates',{}).get(name,q)
   else:continue
  v=z['exterior_v'];f=z['exterior_f'];tag=z['face_patch'];V,C,Q=solid(v,f)
  ck(name+' finite coordinates and actual triangle indices',np.isfinite(v).all() and np.all((f>=0)&(f<len(v))) and np.max(f)<len(v))
  ck(name+' actual volume geometric centroid',abs(V*1000-rec['outer_volume_L'])<1e-7 and np.max(abs(C*1000-rec['outer_geometric_center_mm']))<1e-6,{'outer_L':V*1000,'centroid_mm':(C*1000).tolist()})
  # Edges retain direction; every oriented edge must be paired oppositely.
  e=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);fi=np.tile(np.arange(len(f)),3);key=np.sort(e,axis=1);ix=np.lexsort(key.T[::-1]);key=key[ix];e=e[ix];fi=fi[ix];uniq,cnt=np.unique(key,axis=0,return_counts=True)
  ii=np.where(np.all(key[:-1]==key[1:],axis=1))[0];same=int(np.count_nonzero(np.all(e[ii]==e[ii+1],axis=1)))
  ck(name+' every edge exactly two incident faces',np.all(cnt==2),int(np.count_nonzero(cnt!=2)))
  ck(name+' paired face winding opposite',same==0,same)
  tri=v[f];norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);area=np.linalg.norm(norm,axis=1);norm/=np.maximum(area[:,None],1e-99)
  ck(name+' no degenerate triangles',np.min(area)>1e-12,{'min_area_m2':float(area.min()/2)})
  pair=np.stack([fi[ii],fi[ii+1]],1);angle=np.rad2deg(np.arccos(np.clip(np.sum(norm[pair[:,0]]*norm[pair[:,1]],axis=1),-1,1)));noncap=(tag[pair[:,0]]!='cut_caps')&(tag[pair[:,1]]!='cut_caps')
  rr=rec['topology']['noncap_shared_angles'];maxAng=angle[noncap].max()
  ck(name+' independent shared normal angle statistics',abs(maxAng-rr['max_deg'])<1e-6 and abs(np.percentile(angle[noncap],95)-rr['p95_deg'])<1e-6,{'max_deg':float(maxAng),'p95_deg':float(np.percentile(angle[noncap],95))})
  bad=(angle>90)&noncap
  ck(name+' no non-cap folded normal pair >90°',not bad.any(),{'count':int(bad.sum()),'patch_pairs':dict(collections.Counter(str(a)+'/'+str(b) for a,b in zip(tag[pair[bad,0]],tag[pair[bad,1]])))})
  for patch,(a,b) in {'trunk_branch_R':('trunk','branch_R'),'trunk_branch_L':('trunk','branch_L'),'crotch_seam':('branch_R','branch_L'),'branch_leg_R':('branch_R','leg_R'),'branch_leg_L':('branch_L','leg_L')}.items():
   mm=((tag[pair[:,0]]==a)&(tag[pair[:,1]]==b))|((tag[pair[:,0]]==b)&(tag[pair[:,1]]==a));p=rec['topology']['patch_boundary_angles'][patch]
   ck(name+' shared patch '+patch+' angle independent',int(mm.sum())==p['edge_count'] and (not mm.any() or (abs(angle[mm].max()-p['max_deg'])<1e-6 and abs(np.percentile(angle[mm],95)-p['p95_deg'])<1e-6)))
  for k,r in rec.get('sections',{}).items():
   p=cross(v,f,r['z_mm']/1000+1e-7)
   if k=='max_thigh_hypothesis':p=p[(p[:,:,0]>0).all(1)]
   ck(name+' section '+k+' actual width/depth/perimeter',abs(np.ptp(p[:,:,0])*1000-r['width_mm'])<1e-6 and abs(np.ptp(p[:,:,1])*1000-r['depth_mm'])<1e-6 and abs(np.linalg.norm(p[:,1]-p[:,0],axis=1).sum()*1000-r['perimeter_mm'])<1e-6)
  def raster(h):
   seg=cross(v,f,h);out=np.zeros((len(x),len(y)),bool)
   if not len(seg):return out
   a,b=seg[:,0],seg[:,1]
   for j,t in enumerate(y):
    mask=(a[:,1]>t)!=(b[:,1]>t)
    if mask.any():
     tx=a[mask,0]+(t-a[mask,1])*(b[mask,0]-a[mask,0])/(b[mask,1]-a[mask,1])
     out[:,j]=(np.searchsorted(np.sort(tx),x,side='right')%2)==1
   return out
  cnt=collections.Counter();tot=collections.Counter()
  for k in range(1,len(zs)-1,5):
   h=zs[k];inside=raster(h);l=labels[:,:,k]
   for i,n in enumerate(names):
    if n in ('AIR','FAT_SKIN'):continue
    m=l==i;tot[n]+=int(m.sum());cnt[n]+=int(np.count_nonzero(m&~inside))
  for group in ['PELVIS','FEMUR','GMAX','GMED','GMIN','TFL','QUAD','HAM','ADD','ILIOPSOAS','FASCIA','OTHER']:
   n=sum(cnt[k] for k in cnt if k.startswith(group));t=sum(tot[k] for k in tot if k.startswith(group))
   ck(name+' sampled prior L '+group+' within exterior',n==0,{'outside_cells':n,'sampled_centers':t,'scope':'prior L projection at 25mm step, not same anatomical body'})
  pending(name+' physical anatomical support and actual continuous intersection','prior L projection only, no new tissue fitting, actual self intersections should be evaluated separately, no adopted style/body approval')
