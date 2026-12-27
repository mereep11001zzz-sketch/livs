"""WORLD141: new globally reconstructed implicit skin from anatomical section/crease signed constraints,
and independently generated anatomical paths sharing same input coordinate system. No old mesh read.
"""
import pathlib,json,numpy as np,hashlib
from scipy.spatial import cKDTree
from scipy.sparse.linalg import spsolve
from scipy.sparse import eye
from scipy.ndimage import label as components,generate_binary_structure
import vtk
from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy
P=pathlib.Path(__file__).resolve().parent
assert hashlib.sha256((P/'registration.json').read_bytes()).hexdigest()==(P/'registration.sha256').read_text().split()[0]
# Shape input variation is exploratory body design, not one measured subject.
profiles={
 'A':{'leg_w':1.,'leg_d':1.,'hip_w':1.,'hip_d':1.,'waist_w':1.,'waist_d':1.,'cx':.100,'crotch':.79327,'head_x':.080},
 'B':{'leg_w':1.07,'leg_d':1.08,'hip_w':1.075,'hip_d':1.055,'waist_w':.975,'waist_d':1.035,'cx':.106,'crotch':.798,'head_x':.084}}
def loop(z,cx,rx,front,back,cy,df=0,db=0):
 a=np.arange(36)*2*np.pi/36;x=cx+rx*np.sin(a);co=np.cos(a)
 y=cy-np.where(co>=0,front,back)*co
 if cx==0:
  y=cy+(y-cy)*(1-np.where(co>=0,df,db)*np.exp(-(x/.044)**2))
 return np.c_[x,y,np.full(len(a),z)]
def controls(C):
 from scipy.interpolate import PchipInterpolator
 points=[];value=[];kinds=[];surface=[]
 def put(q,val,k):
  q=np.atleast_2d(q);points.extend(q.tolist());value.extend(np.full(len(q),val).tolist());kinds.extend([k]*len(q))
 # Independent longitudinal splines, not horizontal ring constraints only. Actual skin controls have 3D normals
 # from both azimuth and axial derivative; collar-like ringing caused by previous isolated planar normals.
 az=np.arange(28)*2*np.pi/28
 def qloop(zv,which,side=1):
  if which=='leg':
   rows=np.array([(.52,.060,.059,.059,0),(.60,.067,.069,.067,-.002),(.68,.076,.077,.079,-.003),(.735,.084,.086,.089,-.001),(.765,.0887,.091,.0933,.001),(.781,.089,.091,.094,.004)])
   r=PchipInterpolator(rows[:,0],rows[:,1:],axis=0)(np.clip(zv,.52,.781));rx,fr,bk,cy=r;cx=side*C['cx'];rx*=C['leg_w'];fr*=C['leg_d'];bk*=C['leg_d'];df=db=0.
  else:
   rows=np.array([(.812,.176,.091,.107,.005,.54,.43),(.840,.177,.105,.132,.009,.30,.17),(.866,.174,.110,.145,.009,.09,.080),(.88354,.17363,.115,.145,.007,0,.045),(.940,.163,.110,.139,.004,0,.027),(1.020,.148,.103,.125,.002,0,.012),(1.12779,.13662,.104,.1219,-.003,0,0),(1.190,.142,.104,.116,-.002,0,0),(1.260,.150,.108,.118,0,0,0)])
   r=PchipInterpolator(rows[:,0],rows[:,1:],axis=0)(np.clip(zv,.812,1.26));rx,fr,bk,cy,df,db=r;cx=0.
   h=np.clip((1.12-zv)/.24,0,1);rx*=(1-h)*C['waist_w']+h*C['hip_w'];dr=(1-h)*C['waist_d']+h*C['hip_d'];fr*=dr;bk*=dr
  x=cx+rx*np.sin(az);co=np.cos(az);y=cy-np.where(co>=0,fr,bk)*co
  if which!='leg':y=cy+(y-cy)*(1-np.where(co>=0,df,db)*np.exp(-(x/.044)**2))
  return np.c_[x,y,np.full(len(az),zv)]
 def surface_contour(z,kind,side=1):
  q=qloop(z,kind,side);surface.extend(q.tolist())
  dt=np.roll(q,-1,axis=0)-np.roll(q,1,axis=0);dz=qloop(z+.001,kind,side)-qloop(z-.001,kind,side)
  n=np.cross(dt,dz);n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-12)
  put(q,0.,kind);put(q+n*.010,.010,kind+'_outside');put(q-n*.010,-.010,kind+'_inside')
 for z in np.linspace(.52,.781,20):
  for side in [-1,1]:
   surface_contour(z,'leg',side);put([side*C['cx'],0,z],-.045,'thigh_core')
  # independent medial free-air signs
  put([[0,0,z],[0,.04,z],[0,-.035,z]],.005,'inner_gap')
 for z in np.linspace(.812,1.26,30):
  surface_contour(z,'trunk')
  for x in [-.07*C['hip_w'],0,.07*C['hip_w']]:put([x,0,z],-.028 if z<.85 else -.045,'trunk_core')
 for yy in np.linspace(-.032,.052,9):
  dz=.022*((yy-.010)/.042)**2;z=C['crotch']+dz;p=np.array([0,yy,z]);n=np.array([0,2*.022*(yy-.010)/(.042**2),-1.]);n/=np.linalg.norm(n);put(p,0,'saddle_surface');put(p+.007*n,.007,'saddle_outside');put(p-.007*n,-.007,'saddle_inside')
 # additional transition constraints defined longitudinally at oblique quadrants from upper leg to lower trunk.
 # x stays lateral to medial saddle; front/back y separate. Not shared full ring at one height.
 for side in [-1,1]:
  for x0 in [.060,.105,.15]:
   for z in [.789,.803,.816]:
    f0=.085+(.023*(z-.789)/.027);b0=.097+(.026*(z-.789)/.027)
    taper=np.sqrt(max(.08,1-(x0/.177)**2))
    for sy,dep in [(-1,f0),(1,b0)]:
     p=np.array([side*x0,sy*dep*taper+.005,z]);n=np.array([side*x0/.177,sy*taper,-.45]);n/=np.linalg.norm(n)
     put(p,0,'oblique_transition');put(p+.010*n,.010,'oblique_outside');put(p-.010*n,-.010,'oblique_inside')
 for z in np.linspace(.52,1.26,10):
  for x,y in [(.235,0),(-.235,0),(0,.205),(0,-.185)]:put([x,y,z],.04,'outer_air')
 return np.asarray(points),np.asarray(value),np.asarray(kinds),np.asarray(surface)
# Compactly supported global RBF; one smooth implicit field, not sectional height blending.
def phi(d,R):t=np.clip(1-d/R,0,1);return t**4*(4*d/R+1)
def reconstruct(C,step=.005,coarse=False):
 p,val,k,surf=controls(C);tree=cKDTree(p);R=.105
 mat=tree.sparse_distance_matrix(tree,R,output_type='coo_matrix');mat.data=phi(mat.data,R);coef=spsolve(mat.tocsr()+eye(len(p))*1e-4,val-.035)
 resid=mat.tocsr()@coef+.035-val
 gstep=step*2 if coarse else step
 xs=np.arange(-.265,.265+gstep/2,gstep);ys=np.arange(-.220,.250+gstep/2,gstep);zs=np.arange(.50,1.28+gstep/2,gstep)
 shape=(len(xs),len(ys),len(zs));field=np.empty(shape,np.float32)
 # query one z slice at a time; sparse compact kernel efficient. No old support as input.
 XY=np.array(np.meshgrid(xs,ys,indexing='ij')).reshape(2,-1).T
 for j,z in enumerate(zs):
  q=np.c_[XY,np.full(len(XY),z)];m=cKDTree(q).sparse_distance_matrix(tree,R,output_type='coo_matrix');m.data=phi(m.data,R);out=m.tocsr()@coef+.035
  field[:,:,j]=np.maximum(np.maximum(out,.52-z),z-1.26).reshape(len(xs),len(ys))
 if coarse:
  from scipy.ndimage import map_coordinates
  # evaluate compact RBF on a 10mm grid, interpolate cubic onto exact 5mm coordinates; independently verify final mesh.
  inds=np.meshgrid(*[np.arange(2*(n-1)+1)/2 for n in field.shape],indexing='ij',sparse=False)
  field=map_coordinates(field,np.array(inds),order=3,mode='nearest').astype(np.float32)
  xs=np.arange(field.shape[0])*step+xs[0];ys=np.arange(field.shape[1])*step+ys[0];zs=np.arange(field.shape[2])*step+zs[0]
  field=np.maximum(np.maximum(field,.52-zs[None,None,:]),zs[None,None,:]-1.26).astype(np.float32)
 return xs,ys,zs,field,p,val,k,surf,resid
def mesh(field,xs,ys,zs,step):
 im=vtk.vtkImageData();im.SetDimensions(*field.shape);im.SetOrigin(xs[0],ys[0],zs[0]);im.SetSpacing(step,step,step);im.GetPointData().SetScalars(numpy_to_vtk(field.ravel(order='F'),deep=True))
 mc=vtk.vtkFlyingEdges3D();mc.SetInputData(im);mc.SetValue(0,.000017);mc.ComputeNormalsOff();mc.Update();cl=vtk.vtkCleanPolyData();cl.SetInputData(mc.GetOutput());cl.SetTolerance(0);cl.Update();q=cl.GetOutput()
 v=vtk_to_numpy(q.GetPoints().GetData()).astype(float);f=vtk_to_numpy(q.GetPolys().GetConnectivityArray()).reshape(-1,3).astype(np.int32)
 d=(v[f[:,0]]*np.cross(v[f[:,1]],v[f[:,2]])).sum()
 if d<0:f=f[:,::-1].copy()
 return v,f
def metrics(v,f):
 t=v[f];norm=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);sz=np.linalg.norm(norm,axis=1);norm/=np.maximum(sz[:,None],1e-20)
 ed=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);face=np.tile(np.arange(len(f)),3);o=np.lexsort((ed[:,1],ed[:,0]));ed=ed[o];face=face[o];es,n=np.unique(ed,axis=0,return_counts=True);adj=(ed[:-1]==ed[1:]).all(1);pp=np.c_[face[:-1][adj],face[1:][adj]];angles=np.degrees(np.arccos(np.clip((norm[pp[:,0]]*norm[pp[:,1]]).sum(1),-1,1)));cent=v[ed[:-1][adj]].mean(1);sel=(cent[:,2]>.525)&(cent[:,2]<1.255)
 d=(t[:,0]*np.cross(t[:,1],t[:,2])).sum(1)/6;V=d.sum();M=(d[:,None]*t.sum(1)).sum(0)/4
 return {'non2_edges':int((n!=2).sum()),'near_degenerate_faces':int((sz<1e-12).sum()),'noncap_max_deg':float(angles[sel].max()),'noncap_over40':int((angles[sel]>40).sum()),'volume_L':float(V*1000),'geometric_center_mm':(M/V*1000).tolist(),'vertices':len(v),'faces':len(f)}
def sec(v,f,h):
 t=v[f];z=t[:,:,2];sel=(z.min(1)<h)&(z.max(1)>h);t=t[sel];z=z[sel];e=np.zeros((len(t),2,2));n=np.zeros(len(t),int)
 for a,b in [(0,1),(1,2),(2,0)]:
  i=np.where((z[:,a]<h)!=(z[:,b]<h))[0];u=(h-z[i,a])/(z[i,b]-z[i,a]);e[i,n[i]]=t[i,a,:2]+u[:,None]*(t[i,b,:2]-t[i,a,:2]);n[i]+=1
 return e
def support(C,xs,ys,zs,field,step):
 X,Y,Z=np.meshgrid(xs,ys,zs,indexing='ij',sparse=True);shape=field.shape
 def cap(a,b,ra,rb=None):
  a=np.array(a);b=np.array(b);d=b-a;t=np.clip(((X-a[0])*d[0]+(Y-a[1])*d[1]+(Z-a[2])*d[2])/(d@d),0,1);return np.sqrt((X-a[0]-t*d[0])**2+(Y-a[1]-t*d[1])**2+(Z-a[2]-t*d[2])**2)-(ra+((rb if rb is not None else ra)-ra)*t)
 def ell(c,r):return (np.sqrt(((X-c[0])/r[0])**2+((Y-c[1])/r[1])**2+((Z-c[2])/r[2])**2)-1)*min(r)
 air=field>=0;domain=~air;names=['AIR'];rho=[0];fields={};bones={};landmarks={}
 for side,suf in [(1,'R'),(-1,'L')]:
  mx=lambda x:side*x
  hj=(mx(C['head_x']),-.023,.914);asis=(mx(.1135*C['hip_w']),-.080,1.021);ps=(mx(.066*C['hip_w']),.075,1.030);crest=(mx(.119*C['hip_w']),.015,1.080);gt=(mx(.116*C['hip_w']),.008,.876);isch=(mx(.052*C['hip_w']),.042,.880);pub=(mx(.017),-.046,.921);shaft=(mx(C['cx']),0,.52)
  landmarks[suf]={'HJC':hj,'ASIS':asis,'PSIS':ps,'ILIAC_CREST':crest,'GT':gt,'ISCHIAL':isch,'PUBIS':pub,'FEMORAL_CUT':shaft}
  # new thin iliac plate between known landmarks; femoral head/cavity explicitly separated.
  wing=ell((mx(.088*C['hip_w']),.015,1.008),(.049,.076,.080));plate=np.maximum(wing,np.abs(X*side-(.084+.025*(Z-1.008)/.08+.014*Y/.076))-.009)
  pb=np.minimum.reduce([plate,cap(ps,crest,.010,.012),cap(crest,asis,.012,.012),cap(ps,isch,.013,.017),cap(isch,pub,.016,.012)])
  cup=np.maximum(ell(hj,(.035,.033,.035)),X*side-(C['head_x']+.003));pb=np.minimum(pb,cup)
  fem=np.minimum.reduce([ell(hj,(.0218,)*3),cap(hj,gt,.0132,.016),cap(gt,shaft,.016,.0135)])
  pb=np.maximum(pb,.006-fem)
  bones['PELVIS_'+suf]=pb;bones['FEMUR_'+suf]=fem
  # New muscle path fields parameterized by shared skeletal anchor coordinates; no old voxels.
  # Path tube volumes and source overlaps are retained as diagnostics, not claimed anatomy.
  def path(seq,rad):return np.minimum.reduce([cap(a,b,r1,r2) for a,b,r1,r2 in zip(seq[:-1],seq[1:],rad[:-1],rad[1:])])
  fields['GMAX_'+suf]=path([ps,(mx(.075*C['hip_w']),.077,.976),(mx(.086*C['hip_w']),.096,.906),(mx(.118*C['hip_w']),.030,.827)],[.012,.030,.033,.012])
  fields['GMED_'+suf]=path([crest,(mx(.125*C['hip_w']),.019,.972),gt],[.012,.024,.010])
  fields['GMIN_'+suf]=path([asis,(mx(.100*C['hip_w']),-.025,.972),(gt[0],-.018,gt[2])],[.009,.015,.009])
  fields['TFL_'+suf]=path([(asis[0],-.035,1.013),(mx(.137*C['hip_w']),-.039,.947),(mx(.147*C['hip_w']),.004,.808)],[.008,.012,.008])
  fields['QUAD_'+suf]=path([(asis[0]*.86,-.060,.987),(mx(C['cx']),-.049,.822),(mx(C['cx']),-.052,.710),(shaft[0],-.028,.52)],[.010,.027,.039*C['leg_w'],.026])
  fields['HAM_'+suf]=path([isch,(mx(C['cx']*.80),.042,.816),(mx(C['cx']),.046,.715),(shaft[0],.028,.52)],[.013,.025,.034*C['leg_w'],.023])
  fields['ADD_'+suf]=path([pub,(mx(.049),-.012,.825),(mx(.058),.003,.710),(shaft[0]*.75,.008,.52)],[.010,.025,.028,.015])
 other=np.minimum(ell((0,-.012,1.118),(.084*C['waist_w'],.074*C['waist_d'],.146)),ell((0,-.010,.966),(.057,.060,.106)))
 # Exclusive spatial material allocation. Raw source fields individually retained for failure audit; do not trim invisibly.
 names=['AIR']+list(bones)+list(fields)+['OTHER','FAT_SKIN'];rho=np.array([0]+[1500]*len(bones)+[1040]*len(fields)+[1000,920]);ids={k:i for i,k in enumerate(names)}
 labels=np.zeros(shape,np.uint8);labels[domain]=ids['FAT_SKIN'];minphi=np.full(shape,np.inf,np.float32)
 raw={};counts=np.zeros(shape,np.uint8)
 for k,q in fields.items():
  r=q<0;counts+=r;raw[k]={'raw_voxels':int(r.sum()),'outside_skin_voxels':int((r&air).sum())}
  sel=r&domain&(q<minphi);labels[sel]=ids[k];minphi[sel]=q[sel]
 r=other<0;counts+=r;raw['OTHER']={'raw_voxels':int(r.sum()),'outside_skin_voxels':int((r&air).sum())};labels[domain&r]=ids['OTHER']
 for k,q in bones.items():
  r=q<0;counts+=r;raw[k]={'raw_voxels':int(r.sum()),'outside_skin_voxels':int((r&air).sum())};labels[domain&r]=ids[k]
 # material accounting from grid shared cells, actual voxel interface manifold check generated per label.
 stats={}
 for k in names[1:]:
  m=labels==ids[k];n,cn=components(m,structure=generate_binary_structure(3,1));raw.setdefault(k,{})['assigned_voxels']=int(m.sum());stats[k]={'grid_volume_L':float(m.sum()*step**3*1000),'connected_components_6':int(cn)}
 # check interface ownership via all positive-axis pairs and material-specific edge valence, using integer shared corners
 Vshape=tuple(i+1 for i in shape);corn=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]],int);fc=[[0,4,7,3],[1,2,6,5],[0,1,5,4],[3,7,6,2],[0,3,2,1],[4,5,6,7]]
 padded=np.pad(labels,1);Q=[];O=[]
 for axis in range(3):
  d=np.zeros(3,int);d[axis]=1;a=padded[1:1+shape[0],1:1+shape[1],1:1+shape[2]];b=padded[1+d[0]:1+d[0]+shape[0],1+d[1]:1+d[1]+shape[1],1+d[2]:1+d[2]+shape[2]]
  ii=np.argwhere(a!=b);ix=tuple(ii.T);q=ii[:,None,:]+corn[fc[axis*2+1]];Q.append(np.ravel_multi_index(q.transpose(2,0,1),Vshape));O.append(np.c_[a[ix],b[ix]])
  ii=np.argwhere((a!=0)&(np.indices(shape,sparse=True)[axis]==0));ix=tuple(ii.T);q=ii[:,None,:]+corn[fc[axis*2]];Q.append(np.ravel_multi_index(q.transpose(2,0,1),Vshape));O.append(np.c_[a[ix],np.zeros(len(ii),np.uint8)])
 Q=np.concatenate(Q);O=np.concatenate(O);u,idx=np.unique(Q,return_inverse=True);Q=idx.reshape(-1,4).astype(np.int32);iv=np.array(np.unravel_index(u,Vshape)).T*step+np.array([xs[0],ys[0],zs[0]])-step/2
 for k in names[1:]:
  i=ids[k];sel=(O[:,0]==i)|(O[:,1]==i);q=Q[sel].copy();flip=O[sel,1]==i;q[flip]=q[flip,::-1];f=np.vstack([q[:,[0,1,2]],q[:,[0,2,3]]]);ed=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);_,n=np.unique(ed,axis=0,return_counts=True);stats[k]['non2_edges']=int((n!=2).sum())
 mvol=sum(x['grid_volume_L'] for x in stats.values());mass=sum(stats[k]['grid_volume_L']*rho[ids[k]]/1000 for k in stats)
 r={'landmarks':landmarks,'raw':raw,'material':stats,'multiple_proxy_overlap_cells':int((counts>1).sum()),'raw_bone_bone_overlap_cells':int(sum(((bones['PELVIS_'+s]<0)&(bones['FEMUR_'+s]<0)).sum() for s in ['R','L'])),'assigned_missing_cells':int((domain&(labels==0)).sum()),'assigned_outside_cells':int((air&(labels>0)).sum()),'material_grid_volume_L':mvol,'material_grid_mass_kg':mass}
 return r,dict(label_grid=labels,grid_origin_m=np.array([xs[0],ys[0],zs[0]])-step/2,step_m=step,material_names=np.array(names),density_kg_m3=rho,interface_v=iv,interface_q=Q,interface_owner=O)
if __name__=='__main__':
 import sys
 mode=sys.argv[1] if len(sys.argv)>1 else 'A';C=profiles['A'];step=.005;coarse=True
 xs,ys,zs,field,p,val,k,surf,resid=reconstruct(C,step,coarse);v,f=mesh(field,xs,ys,zs,step);met=metrics(v,f)
 sup,arr=support(C,xs,ys,zs,field,step);out={'profile':C,'coarse_RBF_grid_m':.010 if coarse else .005,'final_mesh_grid_m':step,'surface_fit_max_residual_mm':float(np.max(abs(resid))*1000),'surface_fit_RMS_mm':float(np.sqrt(np.mean(resid**2))*1000),'surface_metrics':met,'support':sup,'sections':{},'smooth_grid_volume_relative_error':abs(sup['material_grid_volume_L']-met['volume_L'])/met['volume_L']}
 for name,h in [('thigh',.76827),('crotch_below',C['crotch']-.003),('crotch_above',C['crotch']+.005),('hip',.88354),('waist',1.12779)]:
  e=sec(v,f,h+.000001)
  if name=='thigh':e=e[(e[:,:,0]>0).all(1)]
  if len(e):out['sections'][name]={'z_mm':h*1000,'width_mm':float(np.ptp(e[:,:,0])*1000),'depth_mm':float(np.ptp(e[:,:,1])*1000),'perimeter_mm':float(np.linalg.norm(e[:,1]-e[:,0],axis=1).sum()*1000)}
 # geometric transform invariance test (not posed deformation): rigid yaw around z + translation preserves volume and relative landmarks
 th=.37;R=np.array([[np.cos(th),-np.sin(th),0],[np.sin(th),np.cos(th),0],[0,0,1]]);t=v@R.T+[.12,-.08,.05];mt=metrics(t,f);out['rigid_transform_check']={'volume_difference_ml':(mt['volume_L']-met['volume_L'])*1000,'non2_edges':mt['non2_edges']}
 np.savez_compressed(P/f'candidate-{mode}.npz',exterior_v=v,exterior_f=f,skin_control_points=p,skin_control_signed_values=val,skin_control_kind=k,skin_surface_points=surf,field_grid=field,**arr)
 (P/f'{mode}-results.json').write_text(json.dumps(out,indent=2)+'\n');print(mode,met,out['sections'],{k:sup[k] for k in ['material_grid_volume_L','multiple_proxy_overlap_cells','raw_bone_bone_overlap_cells','assigned_missing_cells','assigned_outside_cells']})
