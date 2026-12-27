"""Reference-constrained NEW implicit outer envelope, not deformation of old rings.
Closed diagnostic local domain knee-level 0.52 to upper abdomen 1.26. No production.
"""
import pathlib,numpy as np,json,hashlib
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq
import vtk
from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy
P=pathlib.Path(__file__).resolve().parent
S=P.parent/'w132-body/parallel/field-local.npz'
s=np.load(S)
assert hashlib.sha256(S.read_bytes()).hexdigest()=='0661743c7d1fa4a5ab3cbed2a175ec2b7784ebd72f77ede02ba50f8edf7404e0'
parts=['waist','pelvis','thigh.R','thigh.L']
def moments(v,f):
 t=v[f];d=np.einsum('ni,ni->n',t[:,0],np.cross(t[:,1],t[:,2]))/6
 V=d.sum();M=(d[:,None]*t.sum(1)).sum(0)/4
 if V<0:return -V,-M
 return V,M
vols={}
for p in parts:
 vols[p]=[moments(s[f'{p}_{i}_v'],np.vstack([s[f'{p}_{i}_f'],s[f'{p}_{i}_cap']]))[0] for i in range(4)]
V0=sum(x[-1] for x in vols.values())
def interp(z,levels,values):return PchipInterpolator(levels,values,extrapolate=False)(np.clip(z,levels[0],levels[-1]))
def smoothmin(a,b,k):
 h=np.maximum(k-abs(a-b),0)/np.maximum(k,1e-6)
 return np.minimum(a,b)-.25*k*h*h
def ellipse(x,y,rx,ry):
 return (np.sqrt((x/rx)**2+(y/ry)**2)-1)*np.minimum(rx,ry)
# all levels EXCEPT measured crotch candidate .845, breadth .344 and circumferences below are hypothetical design interpolation.
# AIST/HQL 2003 independent male marginal medians scaled by 1800/1695, not one measured human.
fdata=json.load(open(P/'reference-input.json'))
SCALE=1.8/1.695
C=fdata['male_median_mm']['waist_min_girth']*SCALE/1000
def ec(a,b):return np.pi*(3*(a+b)-np.sqrt((3*a+b)*(a+3*b)))
def bfor(a,c):return brentq(lambda b:ec(a,b)-c,.015,.25)
zhip=.832*SCALE; ztroch=.825*SCALE; zc=.747*SCALE; zw=1.062*SCALE
# measured hip and trochanter widths/depths directly scaled; waist depth inferred from ellipse and circumference.
hipx=.327*SCALE/2; hipy=.2445*SCALE/2; wx=.2573*SCALE/2; wy=bfor(wx,C); tx=.167*SCALE/2;ty=.1735*SCALE/2
def field(x,y,z,depthadjust=0.):
 # Proximal thigh height is hypothetical, shortly below crotch; max W/D measurements do not specify same person's z.
 # The knee and upper domain radii are preserved interface hypotheses only.
 lr=interp(z,[.52,.60,.70,zc-.025,zc,.85,.91,.99,1.26],[.0607,.067,.081,tx,tx,.085,.071,.04,.03])
 ld=interp(z,[.52,.60,.70,zc-.025,zc,.85,.91,.99,1.26],[.0578,.066,.081,ty,ty,.079,.07,.04,.03])
 lc=interp(z,[.52,.60,.70,zc-.025,zc,.85,.91,.99,1.26],[.100,.100,.100,.100,.094,.090,.08,.075,.075])
 ly=interp(z,[.52,.60,.70,zc,.85,.92,1.26],[0,-.003,-.008,.001,.009,.013,0])
 # smooth blending drives the crotch split; margin changes below measured planes are distinct sensitivity trial only
 bump=np.sin(np.pi*np.clip((z-.52)/(.70-.52),0,1))**2+np.sin(np.pi*np.clip((z-zhip)/(zw-zhip),0,1))**2
 leg=ellipse(np.abs(x)-lc,y-ly,lr,np.maximum(.02,ld+depthadjust*bump))
 leg=np.maximum(leg,z-1.005)
 trx=interp(z,[.73,.76,zc,.83,ztroch,zhip,.94,1.02,zw,1.26],[.025,.06,.106,.151,.326*SCALE/2,hipx,hipx*.97,.150,wx,.1395])
 try_=interp(z,[.73,.76,zc,.83,ztroch,zhip,.94,1.02,zw,1.26],[.021,.040,.072,.105,.245*SCALE/2,hipy,hipy*.98,.113,wy,.1073])
 cy=interp(z,[.73,zc,.83,zhip,.94,1.02,zw,1.26],[.006,.008,.014,.015,.01,.002,-.004,0])
 tr=ellipse(x,y-cy,trx,np.maximum(.02,try_+depthadjust*bump))
 tr=np.maximum(tr,zc-z)
 k=.026*np.exp(-((z-.83)/.065)**4)+.0002
 result=smoothmin(leg,tr,k)
 return np.maximum(np.maximum(result,.52-z),z-1.26)
def grid(step):
 x=np.arange(-.29,.29+step/2,step); y=np.arange(-.25,.25+step/2,step); z=np.arange(.50,1.28+step/2,step)
 return x,y,z
def mesh(adjust,step=.003):
 x,y,z=grid(step);phi=field(x[:,None,None],y[None,:,None],z[None,None,:],adjust).astype(np.float32)
 # avoid coincident zero-level lattice degeneracies
 image=vtk.vtkImageData();image.SetDimensions(*phi.shape);image.SetOrigin(x[0],y[0],z[0]);image.SetSpacing(step,step,step)
 data=numpy_to_vtk(np.ravel(phi,order='F'),deep=True);image.GetPointData().SetScalars(data)
 alg=vtk.vtkFlyingEdges3D();alg.SetInputData(image);alg.SetValue(0,0.000031);alg.ComputeNormalsOff();alg.Update()
 out=alg.GetOutput();cl=vtk.vtkCleanPolyData();cl.SetInputData(out);cl.SetTolerance(0);cl.Update();out=cl.GetOutput()
 v=vtk_to_numpy(out.GetPoints().GetData()).astype(float);f=vtk_to_numpy(out.GetPolys().GetConnectivityArray()).reshape(-1,3).astype(np.int32)
 if np.einsum('ni,ni->n',v[f[:,0]],np.cross(v[f[:,1]],v[f[:,2]])).sum()<0:f=f[:,::-1].copy()
 return v,f
def sec(v,f,h,axis=2):
 t=v[f];z=t[:,:,axis];active=(z.min(1)<h)&(z.max(1)>h);t=t[active];z=z[active];coords=[i for i in range(3) if i!=axis]
 ep=np.zeros((len(t),2,2));cnt=np.zeros(len(t),int)
 for i,j in [(0,1),(1,2),(2,0)]:
  ii=np.where((z[:,i]<h)!=(z[:,j]<h))[0];a=(h-z[ii,i])/(z[ii,j]-z[ii,i]);ep[ii,cnt[ii]]=t[ii,i][:,coords]+a[:,None]*(t[ii,j][:,coords]-t[ii,i][:,coords]);cnt[ii]+=1
 return ep
def stats(v,f,adjust):
 V,M=moments(v,f); edges=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);_,counts=np.unique(edges,axis=0,return_counts=True)
 # compare unchanged P0 internal proxy support against candidate field, no tissue correction.
 containment={}
 for p in parts:
  for j in range(3):
   a=s[f'{p}_{j}_v'];phi=field(a[:,0],a[:,1],a[:,2],adjust)
   exc=(phi>.0001);containment[f'{p}:{j}']={'outside_vertices':int(exc.sum()),'total':len(a),'maximum_positive_field_mm':float(max(phi.max(),0)*1000)}
 # measure geometric maximum hip breadth restrict region .88–1.03; estimate girths by clipped contour lengths (sum all components).
 sections={}
 for h in sorted(set([.70,zc-.025,zc,ztroch,zhip,zw,.85,.90,1.015,1.08,1.19])):
  ep=sec(v,f,h);sections[str(h)]={'breadth_mm':float(np.ptp(ep[:,:,0])*1000),'depth_mm':float(np.ptp(ep[:,:,1])*1000),'total_perimeter_mm':float(np.linalg.norm(ep[:,1]-ep[:,0],axis=1).sum()*1000)}
 crotch=brentq(lambda h:float(field(np.array(0),np.array(0),np.array(h),adjust)),.75,.93)
 return dict(vertices=len(v),faces=len(f),non2_edges=int((counts!=2).sum()),volume_L=V*1000,old_volume_L=V0*1000,mass_delta_kg=(V-V0)*920,com_local_mm=(M/V*1000).tolist(),proxy_crotch_center_root_mm=crotch*1000,inner_containment_field=containment,section_metrics=sections,adjust_m=adjust)
# produce raw reference candidate, then a constrained alternate if feasible (sensitivity only)
out={}
v0,f0=mesh(0.); Vraw=moments(v0,f0)[0]
# numerical mass sensitivity, not anatomy fit; only run if bracket feasible.
low,high=-.035,.035
def fn(a):
 v,f=mesh(a,.005);return moments(v,f)[0]-V0
fl,fh=fn(low),fn(high)
alt=[]
if fl*fh<0:
 root=brentq(fn,low,high,xtol=.0001)
 alt=[('G',root)]
for name,adjust in [('F',0.),*alt]:
 v,f=mesh(adjust);out[name]=stats(v,f,adjust);np.savez_compressed(P/f'candidate-{name}.npz',exterior_v=v,exterior_f=f,source_blob='b7f83d963cb90ff61ca138aeb1dbe87e2099552d')
(P/'results.json').write_text(json.dumps({'reference':fdata,'source_partition_volumes_m3':vols,'mass_sensitivity_5mm_bracket_m3':[fl,fh],'candidate':out},indent=2)+'\n')
print(json.dumps(out,indent=2))
