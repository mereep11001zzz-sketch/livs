"""WORLD137: explicit anatomical landmarks->muscle path patches->one material partition.
One shared cell lattice, all boundary quads are owned interfaces. Diagnostic only.
"""
import pathlib,json,numpy as np,hashlib
from scipy.ndimage import distance_transform_edt,binary_fill_holes,label as cc,generate_binary_structure,gaussian_filter
P=pathlib.Path(__file__).resolve().parent
STEP=.005
xs=np.arange(-.25,.25+STEP/2,STEP);ys=np.arange(-.20,.25+STEP/2,STEP);zs=np.arange(.515,1.265+STEP/2,STEP)
X,Y,Z=np.meshgrid(xs,ys,zs,indexing='ij',sparse=True)
shape=(len(xs),len(ys),len(zs)); xx=np.broadcast_to(X,shape); yy=np.broadcast_to(Y,shape); zz=np.broadcast_to(Z,shape)
# Named anatomical coordinates are hypotheses, except independently published head-center separation/diameter.
# Anatomical right +X; anterior -Y; upward +Z. Neutral static diagnostic only.
L={'ASIS':(.1135,-.083,1.021),'PSIS':(.065,.083,1.029),'ILIAC_POST':(.083,.067,1.061),'ILIAC_LAT':(.121,.018,1.069),'ILIAC_ANT':(.113,-.060,1.055),'SACRUM':(.015,.069,.995),'ISCHIAL_TUBEROSITY':(.052,.046,.879),'PUBIS':(.016,-.047,.918),'ADDUCTOR_ORIGIN':(.042,-.018,.889),'AIIS':(.096,-.063,.987),'HJC':(.080,-.0238,.9144),'GT_LAT':(.131,.012,.877),'GT_POST':(.120,.031,.891),'GT_ANT':(.120,-.023,.881),'GLUTEAL_TUBEROSITY':(.117,.033,.827),'IT_BAND':(.150,.002,.807),'FEMORAL_SHAFT_PROX':(.113,.003,.835),'FEMORAL_CUT':(.100,0,.52),'DISTAL_QUAD_CUT':(.101,-.028,.52),'DISTAL_HAM_CUT':(.101,.030,.52),'DISTAL_ADDUCTOR_CUT':(.076,.009,.52)}
def capsule(a,b,r0,r1=None):
 a=np.array(a);b=np.array(b);d=b-a;t=np.clip(((X-a[0])*d[0]+(Y-a[1])*d[1]+(Z-a[2])*d[2])/(d@d),0,1)
 return np.sqrt((X-a[0]-t*d[0])**2+(Y-a[1]-t*d[1])**2+(Z-a[2]-t*d[2])**2)-(r0+((r1 if r1 is not None else r0)-r0)*t)
def ell(c,r):
 return (np.sqrt(((X-c[0])/r[0])**2+((Y-c[1])/r[1])**2+((Z-c[2])/r[2])**2)-1)*min(r)
def mirrored(p,side):return (p[0]*side,p[1],p[2])
def pathfield(points,radii,side):
 pts=[mirrored(p,side) for p in points]
 return np.minimum.reduce([capsule(a,b,r,s) for a,b,r,s in zip(pts[:-1],pts[1:],radii[:-1],radii[1:])])
L['LESSER_TROCHANTER']=(.100,-.011,.849);L['ILIOPSOAS_ORIGIN']=(.055,-.026,1.038);L['FASCIA_ORIGIN']=(.132,-.039,1.014)
# muscle path uses multiple independent bone surface patches, not blobs. Each path attaches via tapered tip.
# Distal cut endpoints represent continuing muscles, not claimed biological insertions.
M={
 'GMAX':{'origin':['ILIAC_POST','SACRUM'],'insertion':['GLUTEAL_TUBEROSITY','IT_BAND'],'paths':[[L['ILIAC_POST'],(.093,.087,1.006),(.094,.097,.927),L['GLUTEAL_TUBEROSITY']],[L['SACRUM'],(.056,.093,.964),(.096,.105,.899),L['IT_BAND']]],'radii':[[.014,.029,.031,.014],[.011,.027,.032,.010]]},
 'GMED':{'origin':['ILIAC_LAT','ILIAC_POST'],'insertion':['GT_LAT','GT_POST'],'paths':[[L['ILIAC_LAT'],(.129,.027,1.004),(.132,.018,.943),L['GT_LAT']],[L['ILIAC_POST'],(.107,.053,1.013),(.126,.036,.946),L['GT_POST']]],'radii':[[.012,.023,.025,.012],[.011,.018,.020,.010]]},
 'GMIN':{'origin':['ILIAC_ANT'],'insertion':['GT_ANT'],'paths':[[L['ILIAC_ANT'],(.108,-.037,1.005),(.114,-.034,.944),L['GT_ANT']]],'radii':[[.010,.015,.016,.009]]},
 'TFL':{'origin':['FASCIA_ORIGIN'],'insertion':['IT_BAND'],'paths':[[L['FASCIA_ORIGIN'],(.142,-.047,.964),(.154,-.021,.903),L['IT_BAND']]],'radii':[[.008,.015,.011,.008]]},
 'QUAD':{'origin':['AIIS','FEMORAL_SHAFT_PROX'],'insertion':['DISTAL_QUAD_CUT'],'paths':[[L['AIIS'],(.104,-.058,.903),(.106,-.055,.766),(.107,-.041,.646),L['DISTAL_QUAD_CUT']],[L['FEMORAL_SHAFT_PROX'],(.140,-.025,.778),(.133,-.026,.66),L['DISTAL_QUAD_CUT']]],'radii':[[.011,.027,.041,.035,.026],[.014,.032,.031,.024]]},
 'HAM':{'origin':['ISCHIAL_TUBEROSITY'],'insertion':['DISTAL_HAM_CUT'],'paths':[[L['ISCHIAL_TUBEROSITY'],(.079,.043,.816),(.105,.047,.729),(.111,.043,.631),L['DISTAL_HAM_CUT']]],'radii':[[.014,.026,.035,.030,.023]]},
 'ADD':{'origin':['ADDUCTOR_ORIGIN','PUBIS'],'insertion':['FEMORAL_CUT','DISTAL_ADDUCTOR_CUT'],'paths':[[L['ADDUCTOR_ORIGIN'],(.055,-.001,.808),(.060,.005,.709),(.073,.006,.620),L['DISTAL_ADDUCTOR_CUT']],[L['PUBIS'],(.051,-.028,.833),(.065,-.010,.752),L['FEMORAL_CUT']]],'radii':[[.012,.028,.031,.025,.017],[.010,.020,.023,.011]]}}
M['ILIOPSOAS']={'origin':['ILIOPSOAS_ORIGIN'],'insertion':['LESSER_TROCHANTER'],'paths':[[L['ILIOPSOAS_ORIGIN'],(.053,-.044,.987),(.055,-.046,.942),(.077,-.035,.884),L['LESSER_TROCHANTER']]],'radii':[[.013,.018,.020,.015,.009]]}
# design patch for tendinous IT band, connected down lateral thigh but distal actual tibial insertion outside scope.
# Bone supporting surfaces constructed from landmark-connected curved plate & caps, with independent spatial occupancy.
def bones(side):
 p=lambda k:mirrored(L[k],side)
 # multiple named attachment patches unified into curved iliac wing band; do not use old bone volume.
 crest=[L['PSIS'],L['ILIAC_POST'],L['ILIAC_LAT'],L['ILIAC_ANT'],L['ASIS'],L['AIIS']]
 pelvis=pathfield(crest,[.010,.012,.012,.010,.011,.014],side)
 # fan ribs approximate ilium plate (1st diagnostic topology).
 for k in ['PSIS','ILIAC_POST','ILIAC_LAT','ILIAC_ANT','ASIS','AIIS']:
  pelvis=np.minimum(pelvis,capsule(p(k),mirrored((.075,.017,.946),side),.009,.016))
 pelvis=np.minimum(pelvis,pathfield([L['PSIS'],L['SACRUM'],L['ISCHIAL_TUBEROSITY'],L['ADDUCTOR_ORIGIN'],L['PUBIS'],(.062,-.022,.956),L['AIIS']],[.014,.014,.022,.016,.015,.014,.012],side))
 # head and socket cup separated 2.5mm radial clearance; not medical cartilage thickness.
 h=p('HJC'); cup=ell(h,(.036,.035,.035));cup=np.maximum(cup,(X*side-.084))
 cavity=ell(h,(.0243,.0243,.0243));pelvis=np.minimum(pelvis,np.maximum(cup,-cavity));pelvis=np.maximum(pelvis,-cavity)
 femur=np.minimum(ell(h,(.0218,)*3),pathfield([L['HJC'],L['GT_LAT'],L['FEMORAL_SHAFT_PROX'],L['FEMORAL_CUT']],[.0132,.019,.015,.013],side))
 femur=np.minimum(femur,pathfield([L['GT_POST'],L['GT_LAT'],L['GT_ANT']],[.013,.016,.012],side))
 femur=np.minimum(femur,capsule(p('GLUTEAL_TUBEROSITY'),p('FEMORAL_SHAFT_PROX'),.010,.013))
 femur=np.minimum(femur,capsule(p('LESSER_TROCHANTER'),p('FEMORAL_SHAFT_PROX'),.011,.012))
 # On this coarse 5mm cell lattice create an explicit 7.5mm interbone opening around the neck and head;
 # not anatomical cartilage width, a diagnostic mesh clearance to prevent false material face contact.
 pelvis=np.maximum(pelvis,.0075-femur)
 return pelvis,femur
# Cell masks are all in common grid. Raw overlapping proxy fields audited before material ownership.
fields={}; groups={};names=['AIR'];density=[0];sid={}
def register(n,phi,rho):
 fields[n]=np.broadcast_to(phi,shape).astype(np.float32);sid[n]=len(names);names.append(n);density.append(rho)
for side,suffix in [(1,'R'),(-1,'L')]:
 pb,fb=bones(side)
 register('PELVIS_'+suffix,pb,1500);register('FEMUR_'+suffix,fb,1500)
 # fascia-like dedicated lateral path volume can share attachment with TFL/GMAX
 t=pathfield([L['FASCIA_ORIGIN'],(.143,-.040,.958),(.153,-.017,.874),L['IT_BAND'],(.146,.002,.690),(.133,.001,.575),(.121,.005,.52)],[.010,.009,.009,.008,.008,.007,.006],side)
 register('FASCIA_'+suffix,t,1050)
 for n,m in M.items():
  phi=np.minimum.reduce([pathfield(ps,rr,side) for ps,rr in zip(m['paths'],m['radii'])])
  register(n+'_'+suffix,phi,1040);groups[n+'_'+suffix]=m
# internal cavity/soft support near trunk, not exact organs; extends to upper cut.
register('OTHER',np.minimum(ell((0,-.010,1.109),(.084,.077,.153)),ell((0,-.005,.966),(.066,.067,.106))),1000)
# construct external envelope from union of internal support occupancy plus independent superficial pad fields.
# Skin follows connected support, fill only explicitly tracked enclosed cavity; no old outer mesh.
inside=np.zeros(shape,bool)
for field in fields.values():inside|=(field<0)
# Smooth, spatially varying fat envelope derived from actual independent structure signed distance.
distance=distance_transform_edt(~inside,sampling=STEP)
# thicker posterior glute pad and anterior abdomen, slimmer knee-side, no match-to-old radii.
pad=.010+.016*np.exp(-((Z-.91)/.095)**2)*np.exp(-((Y-.085)/.09)**2)+.010*np.exp(-((Z-1.08)/.15)**2)*np.exp(-((Y+.07)/.08)**2)
centerpad=.009*np.exp(-((np.abs(X)-.078)/.052)**2)*np.exp(-((Y-.085)/.085)**2)*np.exp(-((Z-.903)/.11)**2)
medial_cleft=.010*np.exp(-(X/.019)**2)*np.exp(-((Y-.107)/.042)**2)*np.exp(-((Z-.93)/.14)**2)
medial_fold=.007*np.exp(-((np.abs(X)-.035)/.038)**2)*np.exp(-((Y-.095)/.05)**2)*np.exp(-((Z-.833)/.018)**2)
pad=np.maximum(.004,pad+centerpad-medial_cleft-medial_fold)
raw_skin=(distance<pad)|inside
# Material closure on shared occupancy; minor morphological smoothing is identified and cannot remove internal.
smoothed=gaussian_filter(raw_skin.astype(np.float32),sigma=1.4)>.42
outer=binary_fill_holes(smoothed|inside)
# domain exactly cell-center z = .52..1.26 inclusive; the grid top/bottom are clipped endpoint planes.
domain=(zz>=.520-1e-8)&(zz<=1.260+1e-8)
outer &=domain;inside &=domain
# Explicit outer topology repair: fill ONE empty neighbor at each checkerboard edge, track every added fat cell.
pre_repair=outer.copy()
for repair_pass in range(8):
 changed=0
 for a,b in [(0,1),(0,2),(1,2)]:
  sl=[]
  for ia,ib in [(0,0),(1,0),(0,1),(1,1)]:
   z=[slice(None)]*3;z[a]=slice(ia,shape[a]-1+ia);z[b]=slice(ib,shape[b]-1+ib);sl.append(tuple(z))
  A,B,C,D=[outer[z] for z in sl]
  p=A&D&~B&~C; q=B&C&~A&~D
  if p.any():
   mask=p&domain[sl[1]];B[mask]=True;changed+=int(mask.sum())
  if q.any():
   mask=q&domain[sl[0]];A[mask]=True;changed+=int(mask.sum())
 if not changed:break
repair_added=int((outer&~pre_repair).sum())
# Every material cell exclusively owned by a label; priority explicit. Muscles use most interior signed distance.
labels=np.zeros(shape,np.uint8);minphi=np.full(shape,np.inf,np.float32)
for n in groups:
 f=fields[n]; s=(f<minphi)&(f<0)&domain
 labels[s]=sid[n];minphi[s]=f[s]
for n in ['OTHER','FASCIA_R','FASCIA_L','FEMUR_R','FEMUR_L','PELVIS_R','PELVIS_L']:
 labels[(fields[n]<0)&domain]=sid[n]
sid['FAT_SKIN']=len(names);names.append('FAT_SKIN');density.append(920);labels[outer&(labels==0)]=sid['FAT_SKIN']
# Internal overlap diagnostics; label partition avoids double-count but discards overlapping raw proxy occupancy. Explicit accounting.
counts=np.zeros(shape,np.uint8)
for f in fields.values():counts+=(f<0)&domain
raw={}
for n,phi in fields.items():
 mask=(phi<0)&domain; retained=(labels==sid[n]);raw[n]={'raw_cells':int(mask.sum()),'assigned_cells':int(retained.sum()),'conflicted_or_lost_cells':int((mask&~retained).sum())}
# Shared indexed interface tessellation, all owner faces exactly paired between materials.
# global integer corner index from cell grid, face outward ordering in XYZ.
Vshape=tuple(n+1 for n in shape)
corners=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]],int)
facecorners=[[0,4,7,3],[1,2,6,5],[0,1,5,4],[3,7,6,2],[0,3,2,1],[4,5,6,7]]
# generate once, each pair records both neighbor labels. Nonzero label boundary of + axis; lower empty outer handled with padding.
padlabels=np.pad(labels,1)
Q=[];own=[]
for axis in range(3):
 d=np.zeros(3,int);d[axis]=1
 a=padlabels[1:1+shape[0],1:1+shape[1],1:1+shape[2]]
 b=padlabels[1+d[0]:1+d[0]+shape[0],1+d[1]:1+d[1]+shape[1],1+d[2]:1+d[2]+shape[2]]
 sel=np.argwhere(a!=b);idx=tuple(sel.T)
 q=sel[:,None,:]+corners[facecorners[axis*2+1]][None,:,:];Q.append(np.ravel_multi_index(q.transpose(2,0,1),Vshape));own.append(np.stack([a[idx],b[idx]],1))
 # negative domain boundary (normally air margin)
 sel=np.argwhere((a!=0)&(np.indices(shape,sparse=True)[axis]==0));idx=tuple(sel.T)
 q=sel[:,None,:]+corners[facecorners[axis*2]][None,:,:];Q.append(np.ravel_multi_index(q.transpose(2,0,1),Vshape));own.append(np.stack([a[idx],np.zeros(len(sel),np.uint8)],1))
Q=np.concatenate(Q);own=np.concatenate(own)
u,idx=np.unique(Q,return_inverse=True);Q=idx.reshape(Q.shape).astype(np.int32)
gridcoords=np.array(np.unravel_index(u,Vshape)).T
v=gridcoords*STEP+np.array([xs[0],ys[0],zs[0]])-STEP/2
# common topology. No separate surface displacement, no inconsistent seams. Optional skin visual render uses mesh as-is.
def faces_for(k):
 if k=='outer':
  sel=(own[:,0]==0)|(own[:,1]==0);q=Q[sel].copy();flip=own[sel,0]==0;q[flip]=q[flip,::-1]
 else:
  sel=(own[:,0]==k)|(own[:,1]==k);q=Q[sel].copy();flip=own[sel,1]==k;q[flip]=q[flip,::-1]
 return np.vstack([q[:,[0,1,2]],q[:,[0,2,3]]]).astype(np.int32)
def moments(f):
 t=v[f]; D=(t[:,0]*np.cross(t[:,1],t[:,2])).sum(1)/6;return float(D.sum()),(D[:,None]*t.sum(1)).sum(0)/4
def edge_bad(f):
 e=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);_,c=np.unique(e,axis=0,return_counts=True);return int((c!=2).sum())
# Contact patch area from actual shared faces and component sizes (no fake chain contacts).
contact=np.zeros((len(names),len(names)),np.int64)
for a,b in own:contact[a,b]+=1;contact[b,a]+=1
stats={};mass=0;totalV=0;totalM=np.zeros(3);ret={'label_grid':labels,'grid_origin_m':np.array([xs[0],ys[0],zs[0]])-STEP/2,'step_m':STEP,'vertex_v':v,'interface_q':Q,'interface_owner':own,'material_names':np.array(names),'density_kg_m3':np.array(density)}
for n in names[1:]+['outer']:
 k='outer' if n=='outer' else sid[n];f=faces_for(k);V,Mm=moments(f)
 if n=='outer': cell=outer;ret['outer_v']=v;ret['outer_f']=f
 else:
  cell=labels==k;mass+=V*density[k];totalV+=V;totalM+=Mm*density[k]
 ncc,ncomp=cc(cell,structure=generate_binary_structure(3,1))
 sz=np.bincount(ncc.ravel())[1:]
 stats[n]={'cells':int(cell.sum()),'volume_L':V*1000,'expected_cell_volume_L':float(cell.sum()*STEP**3*1000),'com_mm':(Mm/V*1000).tolist() if V>0 else None,'non2_edges':edge_bad(f),'components_6':int(ncomp),'largest_component_frac':float(sz.max()/sz.sum()) if len(sz) else 0.}
# patch contact metrics per side. Bone direct contacts counted after ownership (may fail).
attachments={}
for n,g in groups.items():
 base=n[:-2];suffix=n[-1];a=sid[n]
 bd=['PELVIS_'+suffix,'FEMUR_'+suffix,'FASCIA_'+suffix]
 # named patch locus test: contact face midpoint within declared patch radius .04m and proper substrate.
 loc={}
 for endpoint in g['origin']+g['insertion']:
  p=np.array(mirrored(L[endpoint],1 if suffix=='R' else -1))
  type_='FASCIA_'+suffix if endpoint in ['IT_BAND','FASCIA_ORIGIN'] else 'FEMUR_'+suffix if endpoint.startswith(('GT_','GLUTEAL_','FEMORAL_','LESSER_')) else None if endpoint.startswith('DISTAL_') else 'PELVIS_'+suffix
  if type_ is None:
   loc[endpoint]={'requested':'cut continuation; distal insertion outside scope'};continue
  k=sid[type_];s=((own[:,0]==a)&(own[:,1]==k))|((own[:,1]==a)&(own[:,0]==k))
  cent=v[Q[s]].mean(1);dist=np.linalg.norm(cent-p,axis=1)
  loc[endpoint]={'requested':type_,'contact_faces_within_40mm':int((dist<.04).sum()),'contact_area_proxy_mm2':float((dist<.04).sum()*STEP**2*1e6),'nearest_contact_centroid_mm':float(dist.min()*1000) if len(dist) else None}
 attachments[n]={'total_contact_area_proxy_mm2':{b:float(contact[a,sid[b]]*STEP**2*1e6) for b in bd},'patch_local':loc}
# negative topology and accounting checks
outerV=stats['outer']['volume_L']/1000
out={'grid_shape':shape,'step_m':STEP,'domain_z_cell_centres':[.52,1.26],'landmarks_m':L,'muscle_paths':M,'partition':stats,'raw_field_audit':raw,'raw_multiple_occupancy_cells':int((counts>1).sum()),'raw_field_union_cells':int(inside.sum()),'partition_outside_cells':int(np.count_nonzero((labels>0)&~outer)),'partition_missing_cells':int(np.count_nonzero((labels==0)&outer)),'surface_volume_error_ml':(totalV-outerV)*1e6,'mass_kg':mass,'com_mm':(totalM/mass*1000).tolist(),'bone_bone_contact_area_mm2':{s:float(contact[sid['PELVIS_'+s],sid['FEMUR_'+s]]*STEP**2*1e6) for s in ['L','R']},'attachment_checks':attachments,'fill_holes_cells':int((outer&~(smoothed|inside)).sum()),'mesh_vertices':len(v),'owned_interfaces':len(Q),'topology_repair_added_fat_cells':repair_added}
np.savez_compressed(P/'candidate-L.npz',**ret)
(P/'L-results.json').write_text(json.dumps(out,indent=2)+'\n')
print({k:out[k] for k in ['surface_volume_error_ml','mass_kg','com_mm','raw_multiple_occupancy_cells','partition_outside_cells','partition_missing_cells','bone_bone_contact_area_mm2','fill_holes_cells']})
