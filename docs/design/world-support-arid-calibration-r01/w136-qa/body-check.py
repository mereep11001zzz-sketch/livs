B=ROOT/'w136-body'
if (B/'candidate-H.npz').exists():
 masses={}
 for p in sorted(B.glob('candidate-*.npz')):
  z=np.load(p);name=p.stem;vol={};ctr={};geo={}
  for k in [q[:-2] for q in z.files if q.endswith('_v') and q[:-2]+'_f' in z]:
   v=z[k+'_v'];f=z[k+'_f'];V,C,Q=solid(v,f);vol[k]=abs(V);ctr[k]=C;geo[k]=(v,f)
   e=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[0,2]]]),axis=1);ec=np.unique(e,axis=0,return_counts=True)[1]
   ck(name+' '+k+' finite and closed',np.isfinite(v).all() and np.all(f>=0) and np.all(f<len(v)) and np.all(ec==2),{'vertices':len(v),'faces':len(f),'nonmanifold_edges':int(np.count_nonzero(ec!=2))})
  label=name.split('-')[-1];rec=read(B/'J-results.json') if label=='J' else read(B/'results.json')['cases'][label]
  for k,st in rec['meshes'].items():
   ck(name+' '+k+' independent volume/COM',abs(vol[k]*1000-st['volume_L'])<1e-6 and np.max(abs(ctr[k]*1000-st['com_mm']))<1e-5)
  # Bone-union + other + muscle + residual fat; old inner layers not forcibly clipped into new outer.
  tissues=['bone_union','other','muscle','fat_residual']
  density=np.array([1500,1000,1040,920]);vv=np.array([vol[k] for k in tissues]);mass=vv@density;com=np.sum(np.stack([ctr[k] for k in tissues])*vv[:,None]*density[:,None],axis=0)/mass
  ck(name+' independent material mass/COM',abs(mass-rec['total_mass_kg'])<1e-6 and np.max(abs(com*1000-rec['com_mm']))<1e-5,{'mass_kg':mass,'delta_kg':mass-rec['old_mass_kg'],'COM_mm':(com*1000).tolist()})
  rk=sum(vol[k] for k in tissues)-vol['outer'];ck(name+' material volume closure within 0.1L',abs(rk)<.0001,{'tissue_sum_L':sum(vol[k] for k in tissues)*1000,'outer_L':vol['outer']*1000,'residual_L':rk*1000})
  # densities are illustrative; store volume and centroid independently, no anatomical target certification.
  masses[name]={'volumes_L':{k:vol[k]*1000 for k in vol},'centroids_mm':{k:(ctr[k]*1000).tolist() for k in ['outer']+tissues}}
  xx=np.arange(-.30,.301,.001);yy=np.arange(-.25,.251,.001)
  def raster(v,f,h):
   seg=cross(v,f,h);out=np.zeros((len(yy),len(xx)),bool)
   if not len(seg):return out
   a,b=seg[:,0],seg[:,1];dy=b[:,1]-a[:,1]
   for i,y in enumerate(yy):
    mask=(a[:,1]>y)!=(b[:,1]>y)
    if mask.any():
     tx=a[mask,0]+(y-a[mask,1])*(b[mask,0]-a[mask,0])/dy[mask]
     out[i]=(np.searchsorted(np.sort(tx),xx,side='right')%2)==1
   return out
  # independent 1mm grid section ray parity; positive overlap at interfaces may be discretization.
  outside={k:0 for k in tissues[:-1]};overlaps={};unfilled=[];tested=0
  for h in np.arange(.5357,1.255,.025):
   pp={k:raster(*geo[k],h) for k in ['outer']+tissues}
   if not pp['outer'].any():continue
   tested+=1
   for k in tissues[:-1]:outside[k]=max(outside[k],int(np.count_nonzero(pp[k]&~pp['outer'])))
   for i,k in enumerate(tissues):
    for l in tissues[i+1:]:overlaps[(k,l)]=max(overlaps.get((k,l),0),int(np.count_nonzero(pp[k]&pp[l])))
   unfilled.append(int(np.count_nonzero(pp['outer']&~np.logical_or.reduce([pp[k] for k in tissues]))))
  ck(name+' section reconstructions',tested>=25,{'tested':tested})
  for k,n in outside.items():ck(name+' '+k+' sampled containment <=1mm2 grid',n<=1,{'max_sampled_outside_mm2':n})
  for pair,n in overlaps.items():ck(name+' '+str(pair)+' section overlap <=5mm2 grid',n<=5,{'max_sampled_overlap_mm2':n})
  ck(name+' sampled unfilled section <=5mm2 grid',max(unfilled,default=0)<=5,{'max_sampled_unfilled_mm2':max(unfilled,default=0)})
  pending(name+' anatomy and continuous topology','independent 25mm section partition only, not exact global intersection/physiological proof.')
 (P/'mesh-measurements.json').write_text(json.dumps(masses,ensure_ascii=False,indent=2)+'\n')
