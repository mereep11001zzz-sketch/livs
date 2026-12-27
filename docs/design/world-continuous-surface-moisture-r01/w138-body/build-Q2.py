"""Independent sectional scalar interpolation with quartic saddle transition.
No union of support or old shell. Uses M's declared reference controls, different meshing/branch representation.
"""
import pathlib,numpy as np,json
from scipy.interpolate import PchipInterpolator
import vtk
from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy
P=pathlib.Path(__file__).resolve().parent
exec((P/'build.py').read_text().split("if __name__=='__main__':")[0])
c=CFG['M']
def ip(z,levels,values):return PchipInterpolator(levels,values)(np.clip(z,levels[0],levels[-1]))
def sm(t):t=np.clip(t,0,1);return t*t*(3-2*t)
def field(X,Y,Z):
 # The prescribed low thigh and upper trunk are independent closed section curves.
 cx=ip(Z,c['leg_z'],c['leg_cx']);rx=ip(Z,c['leg_z'],c['leg_rx']);fr=ip(Z,c['leg_z'],c['leg_front']);bk=ip(Z,c['leg_z'],c['leg_back']);cy=ip(Z,c['leg_z'],c['leg_shift'])
 yy=Y-cy;ry=np.where(yy<0,fr,bk)
 # Leg sections use the declared superellipse exponent; quartic product constructs one smooth saddle at branch.
 p=((np.abs(X-cx)/rx)**(2/.96)+(np.abs(yy)/ry)**(2/.96)-1)
 q=((np.abs(X+cx)/rx)**(2/.96)+(np.abs(yy)/ry)**(2/.96)-1)
 low=np.minimum(p,q)*np.minimum(rx,ry)
 crotch=c['crotch_z'];pc=(cx/rx)**(2/.96)-1
 k=np.maximum(0.,pc*pc+10*(Z-crotch))
 quartic=(p*q-k)/np.sqrt(1+p*p+q*q)*np.minimum(rx,ry)
 blend=sm((Z-.765)/(.790-.765));branch=(1-blend)*low+blend*quartic
 rw=ip(Z,c['trunk_z'],c['trunk_half_width']);f=ip(Z,c['trunk_z'],c['trunk_front']);b=ip(Z,c['trunk_z'],c['trunk_back']);sh=ip(Z,c['trunk_z'],c['trunk_shift'])
 # posterior-only groove based on same trunk control. Independent skin field, no support dependency.
 groove=c['posterior_groove']*np.exp(-(X/.034)**2)*np.exp(-((Z-ZBR)/.085)**2)*np.maximum((Y-sh)/np.maximum(b,.001),0)**4
 ty=Y-sh+np.minimum(groove,.020)
 rad=np.where(ty<0,f,b)
 trunkf=((abs(X)/rw)**(2/c['trunk_exp'])+(abs(ty)/rad)**(2/c['trunk_exp'])-1)*np.minimum(rw,rad)
 u=sm((Z-.813)/(.884-.813))
 result=(1-u)*branch+u*trunkf
 return np.maximum(np.maximum(result,.52-Z),Z-1.26)
step=.003;xs=np.arange(-.25,.25+step/2,step);ys=np.arange(-.20,.23+step/2,step);zs=np.arange(.50,1.28+step/2,step)
phi=field(xs[:,None,None],ys[None,:,None],zs[None,None,:]).astype(np.float32)
im=vtk.vtkImageData();im.SetDimensions(*phi.shape);im.SetOrigin(xs[0],ys[0],zs[0]);im.SetSpacing(step,step,step)
im.GetPointData().SetScalars(numpy_to_vtk(phi.ravel(order='F'),deep=True))
mc=vtk.vtkFlyingEdges3D();mc.SetInputData(im);mc.SetValue(0,.000137);mc.ComputeNormalsOff();mc.Update()
clean=vtk.vtkCleanPolyData();clean.SetInputData(mc.GetOutput());clean.SetTolerance(0);clean.Update();poly=clean.GetOutput()
v=vtk_to_numpy(poly.GetPoints().GetData()).astype(float);f=vtk_to_numpy(poly.GetPolys().GetConnectivityArray()).reshape(-1,3).astype(np.int32)
if moments(v,f)[0]<0:f=f[:,::-1].copy()
z=v[f].mean(1)[:,2];tag=np.where((z<.5201)|(z>1.2599),'cut_caps',np.where(z<.765,'leg',np.where(z<.884,'local_saddle','trunk')))
np.savez_compressed(P/'candidate-Q2.npz',exterior_v=v,exterior_f=f,face_patch=tag)
V,Mo=moments(v,f)
r={'outer_volume_L':V*1000,'outer_geometric_center_mm':(Mo/V*1000).tolist(),'smooth_vertices':len(v),'smooth_faces':len(f),'topology':topology(v,f,tag),'sections':{},'method':'quartic level-set saddle blended from independent declared low-thigh/upper-trunk section controls at z765–884, no internal support union; 3mm mesh, contour level shifted 0.120mm scalar field diagnostic (not exact displacement)'}
for name,h in [('max_thigh_hypothesis',.768274),('crotch_ref',.793274),('troch_ref',.876106),('buttock_apex_ref',.88354),('waist_min_breadth_ref',1.127788)]:
 e=sec(v,f,h+1e-7);p=e
 if name=='max_thigh_hypothesis':p=e[(e[:,:,0]>0).all(1)]
 r['sections'][name]={'z_mm':h*1000,'width_mm':float(np.ptp(p[:,:,0])*1000),'depth_mm':float(np.ptp(p[:,:,1])*1000),'perimeter_mm':float(np.linalg.norm(p[:,1]-p[:,0],axis=1).sum()*1000)}
(P/'Q2-results.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
