B=ROOT/'w137-body'
if (B/'candidate-K.npz').exists():
 for path in sorted(B.glob('candidate-*.npz')):
  z=np.load(path);name=path.stem; lab=z['label_grid'];origin=z['grid_origin_m'];step=float(z['step_m']);vertices=z['vertex_v'];Q=z['interface_q'];owners=z['interface_owner'];names=z['material_names'].tolist();density=z['density_kg_m3'];N=len(names);sid={n:k for k,n in enumerate(names)}
  shape=lab.shape
  ck(name+' common lattice exact',lab.ndim==3 and np.all(lab>=0) and np.all(lab<N) and np.isfinite(vertices).all() and np.allclose((vertices-origin)/step,np.rint((vertices-origin)/step),atol=1e-9,rtol=0))
  # Verify actual quad geometry and orientation against cell labels, without trusting supplied owner metadata.
  q=vertices[Q];normal=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);nn=np.linalg.norm(normal,axis=1);normals=normal/nn[:,None];mid=q.mean(axis=1)
  ck(name+' actual faces regular cell faces',np.max(abs(nn-step**2))<1e-10 and np.all(np.sum(abs(normals)>.99,axis=1)==1))
  def labels_at(p):
   idx=np.floor((p-origin)/step+1e-8).astype(int);valid=np.all((idx>=0)&(idx<np.array(shape)),axis=1);out=np.zeros(len(p),dtype=int);out[valid]=lab[tuple(idx[valid].T)];return out
  aa=labels_at(mid-step*.25*normals);bb=labels_at(mid+step*.25*normals)
  ck(name+' face owner matches actual neighbor cells',np.array_equal(aa,owners[:,0]) and np.array_equal(bb,owners[:,1]) and np.all(aa!=bb),{'face_count':len(Q),'wrong_owner_count':int(np.count_nonzero((aa!=owners[:,0])|(bb!=owners[:,1])))})
  keys=np.sort(Q,axis=1);ck(name+' no duplicate quads',len(np.unique(keys,axis=0))==len(keys))
  # Independent count from padded coordinate differences, including both exterior boundaries.
  pad=np.pad(lab,1)
  ct=sum(int(np.count_nonzero(np.diff(pad.astype(np.int16),axis=a))) for a in range(3))
  ck(name+' all material-changing faces exactly represented',len(Q)==ct,{'expected':ct,'actual':len(Q)})
  # Surface-derived tetra integrals vs cell-volume/centroid and exact cell count.
  recfile=B/('results.json' if name=='candidate-K' else name.split('-')[-1]+'-results.json')
  rec=read(recfile) if recfile.exists() else {}
  vol=[];moms=[];counts=np.bincount(lab.ravel(),minlength=N);npzout={}
  for k in range(1,N):
   mask=(aa==k)|(bb==k);q=Q[mask].copy();q[bb[mask]==k]=q[bb[mask]==k,::-1]
   f=np.vstack([q[:,[0,1,2]],q[:,[0,2,3]]]);V,C,mat=solid(vertices,f)
   vo=counts[k]*step**3;centre=(np.argwhere(lab==k).mean(axis=0)+.5)*step+origin if counts[k] else np.zeros(3)
   ck(name+' '+names[k]+' volume centroid exact vs voxel',abs(V-vo)<1e-9 and np.max(abs(C-centre))<1e-9,{'volume_L':V*1000,'cells':int(counts[k]),'centroid_mm':(C*1000).tolist()})
   if rec and names[k] in rec.get('partition',{}):
    rr=rec['partition'][names[k]];ck(name+' '+names[k]+' independent volume matches report',abs(rr['volume_L']-V*1000)<1e-7 and abs(rr['expected_cell_volume_L']-vo*1000)<1e-7)
   e=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[0,2]]]),axis=1);ec=np.unique(e,axis=0,return_counts=True)[1];bad=int(np.count_nonzero(ec!=2))
   # voxel contacts can meet at edges; closed volume != manifold mesh
   ck(name+' '+names[k]+' actual edge manifold',bad==0,{'non2_edges':bad})
   vol.append(V);moms.append(C*V*density[k]);npzout[names[k]]={'volume_L':V*1000,'non2_edges':bad}
  from scipy.ndimage import label,generate_binary_structure
  if rec:
   for k in range(1,N):
    cc,num=label(lab==k,structure=generate_binary_structure(3,1));rr=rec['partition'][names[k]];ck(name+' '+names[k]+' independent connected components',num==rr['components_6'],num)
    if names[k].startswith(('GMAX_','GMED_','GMIN_','TFL_','QUAD_','HAM_','ADD_')):ck(name+' '+names[k]+' single connected material group',num==1,num)
  f=z['outer_f'];e=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[0,2]]]),axis=1);ec=np.unique(e,axis=0,return_counts=True)[1];ck(name+' exterior manifold',np.all(ec==2),{'non2_edges':int(np.count_nonzero(ec!=2))})
  V,C,m=solid(z['outer_v'],z['outer_f']);mass=float(np.dot(vol,density[1:]));c=np.sum(moms,axis=0)/mass
  ck(name+' total volume exactly shared partition',abs(sum(vol)-V)<1e-9 and abs(V-int(np.count_nonzero(lab))*step**3)<1e-9)
  ck(name+' total mass and center independently measured',not rec or abs(mass-rec['mass_kg'])<1e-7 and np.max(abs(c*1000-rec['com_mm']))<1e-7,{'mass_kg':mass,'COM_mm':(c*1000).tolist(),'volume_L':V*1000})
  if rec:
   for suffix in ['R','L']:
    a,b=sid['PELVIS_'+suffix],sid['FEMUR_'+suffix];n=int(np.count_nonzero(((aa==a)&(bb==b))|((aa==b)&(bb==a))));ck(name+' '+suffix+' measured bone-bone interface',abs(n*step**2*1e6-rec['bone_bone_contact_area_mm2'][suffix])<1e-8);ck(name+' '+suffix+' no direct bone collision contact',n==0,{'area_mm2':n*step**2*1e6})
   # exact interface patch adjacency measured at saved anatomical landmark coordinates
   for n,a in rec.get('attachment_checks',{}).items():
    k=sid[n]
    for label,A in a['total_contact_area_proxy_mm2'].items():
     i=sid[label];ct=int(np.count_nonzero(((aa==k)&(bb==i))|((aa==i)&(bb==k))))
     ck(name+' '+n+' contact face area '+label,abs(ct*step**2*1e6-A)<1e-7)
    for end,q in a['patch_local'].items():
     if 'contact_faces_within_40mm' not in q:continue
     i=sid[q['requested']];l=np.array(rec['landmarks_m'][end]);l[0]*=1 if n.endswith('_R') else -1
     mask=((aa==k)&(bb==i))|((aa==i)&(bb==k));dist=np.linalg.norm(mid[mask]-l,axis=1)
     ct=int(np.count_nonzero(dist<.04))
     ck(name+' '+n+' '+end+' exact patch count',ct==q['contact_faces_within_40mm'])
     ck(name+' '+n+' '+end+' anatomical patch has contact',ct>0,{'sampled_contact_faces':ct,'actual_physiology':'not proved'})
   # Raw overlaps and group assignment losses remain geometry-model diagnostics, not mass double-count.
   pending(name+' raw proxy field overlap / actual attachments',{'raw_multiple_occupancy_cells':rec.get('raw_multiple_occupancy_cells'),'note':'exclusive resolved voxel ownership does not validate muscle attachment, shared anatomy or material density'})
  pending(name+' actual physical motion, smooth/rendered shape','grid step diagnostic, not physical muscle/tendon mechanics, reference or adopted style.')
