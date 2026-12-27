"""New structured longitudinal topology generated from W141 A inputs, no older skin mesh.
Pair-of-pants with shared medial saddle and intrinsic cage fairing at creation, then actual ray occupancy for support.
"""
import pathlib,numpy as np,json,vtk
from scipy.interpolate import PchipInterpolator
from scipy.sparse import coo_matrix,diags,eye
from scipy.sparse.linalg import spsolve
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
P=pathlib.Path(__file__).resolve().parent
exec((P/'build.py').read_text().split("if __name__=='__main__':")[0])
C=profiles['A'];N=40;th=np.arange(N)*2*np.pi/N;H=N//2;zj=.875
# A independent controls with continuous 3D axis, anterior and posterior profiles deliberately distinct.
legrows=np.array([[.52,.060,.059,.059,0],[.6,.067,.069,.067,-.002],[.68,.076,.077,.079,-.003],[.735,.084,.086,.089,-.001],[.765,.0887,.091,.0933,.001]])
torrows=np.array([[.875,.174,.112,.144,.006],[.88354,.17363,.115,.145,.007],[.94,.163,.110,.139,.004],[1.02,.148,.103,.125,.002],[1.12779,.13662,.104,.1219,-.003],[1.19,.142,.104,.116,-.002],[1.26,.150,.108,.118,0]])
lsp=PchipInterpolator(legrows[:,0],legrows[:,1:],axis=0);tsp=PchipInterpolator(torrows[:,0],torrows[:,1:],axis=0)
def le(z):
 rx,a,b,s=lsp(z);alpha=np.clip((z-.68)/.085,0,1);alpha=alpha*alpha*(3-2*alpha);angle=(1-alpha)*th+alpha*np.where(th<=np.pi,-np.pi*.22+1.44*th,1.22*np.pi+.56*(th-np.pi))
 return np.c_[.1+rx*np.sin(angle),s-np.where(np.cos(angle)>0,a,b)*np.cos(angle),np.full(N,z)]
def tr(z,theta=th):
 rx,a,b,s=tsp(z);x=rx*np.sin(theta);y=s-np.where(np.cos(theta)>0,a,b)*np.cos(theta);y-=.006*np.maximum(-np.cos(theta),0)**4*np.exp(-(x/.034)**2)*np.exp(-((z-zj)/.08)**2);return np.c_[x,y,np.full(len(theta),z)]
vs=[];qs=[]
def add(q):i=len(vs);vs.extend(q.tolist());return np.arange(i,len(vs))
def join(a,b,flip=False):
 for i in range(N):
  j=(i+1)%N;q=[a[i],a[j],b[j],b[i]];qs.append(q[::-1] if flip else q)
r0=add(tr(zj));a=tr(zj)[H];b=tr(zj)[0];u=np.arange(1,H)/H;med=add(np.c_[np.zeros(len(u)),a[1]+(b[1]-a[1])*(.5-.5*np.cos(np.pi*u)),zj-(zj-C['crotch'])*np.sin(np.pi*u)**1.5])
last=r0
for z in np.linspace(zj,1.26,18)[1:]:
 r=add(tr(z));join(last,r);last=r
for side in [1,-1]:
 last=None
 for z in np.linspace(.52,.765,12):
  q=le(z);q[:,0]*=side;r=add(q)
  if last is not None:join(last,r,side<0)
  last=r
 target=np.r_[r0[:H+1],med] if side>0 else np.r_[r0[(-np.arange(H+1))%N],med]
 v1=np.array(vs)[target];v0=le(.765);v0[:,0]*=side
 d0=(le(.765)-le(.764))/.001*.105;d0[:,0]*=side;d1=np.zeros_like(v0);d1[:H+1]=(tr(zj+.001,th[:H+1])-tr(zj,th[:H+1]))/.001*.105;d1[:H+1,0]*=side;d1[H+1:,0]=-side*.045
 delta=v1-v0;d0=np.sign(delta)*np.minimum(np.maximum(d0*np.sign(delta),0),2*abs(delta));d1=np.sign(delta)*np.minimum(np.maximum(d1*np.sign(delta),0),2*abs(delta))
 for t in np.linspace(0,1,12)[1:-1]:
  q=(2*t**3-3*t*t+1)*v0+(t**3-2*t*t+t)*d0+(-2*t**3+3*t*t)*v1+(t**3-t*t)*d1;r=add(q);join(last,r,side<0);last=r
 join(last,target,side<0)
control_v=np.array(vs);control_q=np.array(qs,np.int32)
def sub(v,f):
 nv=len(v);e,ix=np.unique(np.sort(np.stack([f,np.roll(f,-1,axis=1)],axis=-1),axis=-1).reshape(-1,2),axis=0,return_inverse=True);ix=ix.reshape(-1,4);fp=v[f].mean(1);cnt=np.bincount(ix.ravel(),minlength=len(e));es=np.zeros((len(e),3));np.add.at(es,ix.ravel(),np.repeat(fp,4,axis=0));mid=v[e].mean(1);ep=(v[e].sum(1)+es)/(2+cnt[:,None]);bd=cnt==1;ep[bd]=mid[bd]
 vc=np.bincount(f.ravel(),minlength=nv);vf=np.zeros_like(v);np.add.at(vf,f.ravel(),np.repeat(fp,4,axis=0));ve=np.zeros_like(v);ec=np.zeros(nv,int)
 for j in range(2):np.add.at(ve,e[:,j],mid);np.add.at(ec,e[:,j],1)
 vv=(vf/np.maximum(vc,1)[:,None]+2*ve/np.maximum(ec,1)[:,None]+(vc-3)[:,None]*v)/np.maximum(vc,1)[:,None]
 bs=np.zeros_like(v);bc=np.zeros(nv,int)
 for j in range(2):np.add.at(bs,e[bd,j],v[e[bd,1-j]]);np.add.at(bc,e[bd,j],1)
 z=bc>0;vv[z]=.75*v[z]+.25*bs[z]/bc[z,None];i=np.arange(len(f))+nv+len(e)
 return np.vstack([vv,ep,fp]),np.vstack([np.c_[f[:,j],nv+ix[:,j],i,nv+ix[:,(j-1)%4]] for j in range(4)]).astype(np.int32)
v,q=control_v,control_q
for _ in range(2):v,q=sub(v,q)
# End caps after subdivision, exactly planar. Intrinsic initial fairing of entire saddle before export.
f=np.vstack([q[:,[0,1,2]],q[:,[0,2,3]]]);edges=np.sort(np.vstack([q[:,[0,1]],q[:,[1,2]],q[:,[2,3]],q[:,[3,0]]]),axis=1);e,n=np.unique(edges,axis=0,return_counts=True);b=e[n==1];caps=[]
for z,sign in [(.52,-1),(1.26,1)]:
 eb=b[np.all(abs(v[b,2]-z)<1e-8,axis=1)];ls=[eb[v[eb].mean(1)[:,0]>0],eb[v[eb].mean(1)[:,0]<0]] if sign<0 else [eb]
 for es in ls:
  cc=v[np.unique(es)].mean(0);cc[2]=z;k=len(v);v=np.vstack([v,cc]);tri=np.c_[np.full(len(es),k),es];T=v[tri];flip=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0])[:,2]*sign<0;tri[flip]=tri[flip,::-1];caps.append(tri)
f=np.vstack([f,*caps]).astype(np.int32)
def smooth(t):t=np.clip(t,0,1);return t*t*t*(t*(6*t-15)+10)
edges=np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0);a,b=edges.T;A=coo_matrix((np.ones(len(a)*2),(np.r_[a,b],np.r_[b,a])),shape=(len(v),len(v))).tocsr();deg=np.asarray(A.sum(1)).ravel();L=eye(len(v),format='csr')-diags(1/np.maximum(deg,1))@A
x,y,z=v.T;w=smooth((.100-abs(x))/.055)*smooth((z-.735)/.060)*smooth((.965-z)/.050);active=w>1e-8;idx=np.flatnonzero(active);fix=np.flatnonzero(~active);fidelity=.00003+.019*(1-w[idx])**4+.03*((abs(x[idx])<.02)&(z[idx]<.804))
LL=L[:,idx];rhs=-L[:,fix]@v[fix];mat=LL.T@LL+diags(fidelity);prior=v.copy();v[idx]=np.column_stack([spsolve(mat,LL.T@rhs[:,j]+fidelity*v[idx,j]) for j in range(3)])
if (v[f[:,0]]*np.cross(v[f[:,1]],v[f[:,2]])).sum()<0:f=f[:,::-1].copy()
# Ray-defined actual skin occupancy on same support grid; not previous global field or old shell.
step=.005;xs=np.arange(-.265,.265+step/2,step);ys=np.arange(-.22,.25+step/2,step);zs=np.arange(.50,1.28+step/2,step);field=np.full((len(xs),len(ys),len(zs)),.01,np.float32)
pts=vtk.vtkPoints();pts.SetData(numpy_to_vtk(v,deep=True));poly=vtk.vtkPolyData();poly.SetPoints(pts);ca=vtk.vtkCellArray();cell=np.c_[np.full(len(f),3,dtype=np.int64),f.astype(np.int64)];ca.SetCells(len(f),numpy_to_vtkIdTypeArray(cell.ravel(),deep=True));poly.SetPolys(ca);loc=vtk.vtkOBBTree();loc.SetDataSet(poly);loc.BuildLocator();p=vtk.vtkPoints();ids=vtk.vtkIdList()
for i,a in enumerate(xs):
 for j,b in enumerate(zs):
  if a<v[:,0].min() or a>v[:,0].max() or b<.52 or b>1.26:continue
  p.Reset();ids.Reset();loc.IntersectWithLine((a,-.35,b),(a,.35,b),p,ids)
  qy=np.sort([p.GetPoint(k)[1] for k in range(p.GetNumberOfPoints())])
  for lo,hi in zip(qy[::2],qy[1::2]):field[i,(ys>lo)&(ys<hi),j]=-.01
met=metrics(v,f);sup,arr=support(C,xs,ys,zs,field,step);out={'profile':C,'method':'new structured topology generated from A control rows + intrinsic fairing, independent new skin; actual ray grid support occupancy','surface_metrics':met,'support':sup,'sections':{},'smooth_grid_volume_relative_error':abs(sup['material_grid_volume_L']-met['volume_L'])/met['volume_L'],'max_initial_fairing_displacement_mm':float(np.linalg.norm(v-prior,axis=1).max()*1000)}
for name,h in [('thigh',.76827),('crotch_below',C['crotch']-.003),('crotch_above',C['crotch']+.005),('hip',.88354),('waist',1.12779)]:
 e=sec(v,f,h+1e-6)
 if name=='thigh':e=e[(e[:,:,0]>0).all(1)]
 if len(e):out['sections'][name]={'z_mm':h*1000,'width_mm':float(np.ptp(e[:,:,0])*1000),'depth_mm':float(np.ptp(e[:,:,1])*1000),'perimeter_mm':float(np.linalg.norm(e[:,1]-e[:,0],axis=1).sum()*1000)}
th0=.37;R=np.array([[np.cos(th0),-np.sin(th0),0],[np.sin(th0),np.cos(th0),0],[0,0,1]]);mt=metrics(v@R.T+[.12,-.08,.05],f);out['rigid_transform_check']={'volume_difference_ml':(mt['volume_L']-met['volume_L'])*1000,'non2_edges':mt['non2_edges']}
np.savez_compressed(P/'candidate-D.npz',exterior_v=v,exterior_f=f,control_v=control_v,control_q=control_q,field_grid=field,**arr)
(P/'D-results.json').write_text(json.dumps(out,indent=2)+'\n');print(out['surface_metrics'],out['sections'])
