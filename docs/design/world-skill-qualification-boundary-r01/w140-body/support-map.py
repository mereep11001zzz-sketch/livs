"""Same-coordinate T exterior and fixed L material posterior envelope, no anatomy substitution."""
import numpy as np,pathlib,json,hashlib
import vtk
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
P=pathlib.Path(__file__).resolve().parent
D=np.load(P.parent/'w139-body/candidate-T.npz');v=D['exterior_v'];f=D['exterior_f']
L=np.load(P.parent/'w137-body/candidate-L.npz');lab=L['label_grid'];org=L['grid_origin_m'];step=float(L['step_m']);names=list(L['material_names'])
assert hashlib.sha256((P.parent/'w139-body/candidate-T.npz').read_bytes()).hexdigest()=='b08a64d79285f5d0d369a940229e4ce1e04c7dae2a554c946a15d5049247b5be'
assert hashlib.sha256((P.parent/'w137-body/candidate-L.npz').read_bytes()).hexdigest()=='ea3e5a135e14a895b9287cf55b1bc0dd98ad0702a8365fe847d84525f1e31cbd'
x=org[0]+(np.arange(lab.shape[0])+.5)*step;y=org[1]+(np.arange(lab.shape[1])+.5)*step;z=org[2]+(np.arange(lab.shape[2])+.5)*step
pts=vtk.vtkPoints();pts.SetData(numpy_to_vtk(v,deep=True));poly=vtk.vtkPolyData();poly.SetPoints(pts)
ca=vtk.vtkCellArray();cell=np.c_[np.full(len(f),3,dtype=np.int64),f.astype(np.int64)];ca.SetCells(len(f),numpy_to_vtkIdTypeArray(cell.ravel(),deep=True));poly.SetPolys(ca)
loc=vtk.vtkOBBTree();loc.SetDataSet(poly);loc.BuildLocator()
skin=np.full((len(x),len(z)),np.nan);skinfront=skin.copy()
p=vtk.vtkPoints();ids=vtk.vtkIdList()
for i,a in enumerate(x):
 for j,b in enumerate(z):
  if b<.52-1e-6 or b>1.26+1e-6 or abs(a)>.22:continue
  p.Reset();ids.Reset()
  loc.IntersectWithLine((a,.35,b),(a,-.35,b),p,ids)
  if p.GetNumberOfPoints():
   ys=[p.GetPoint(k)[1] for k in range(p.GetNumberOfPoints())];skin[i,j]=max(ys);skinfront[i,j]=min(ys)
materials={k:np.where(np.any(lab==names.index(k),axis=1),np.max(np.where(lab==names.index(k),y[None,:,None]+step/2,-1e9),axis=1),np.nan) for k in names if k!='AIR'}
muscle=[k for k in materials if k.startswith(('GMAX','HAM','GMED','GMIN','TFL'))]
bone=[k for k in materials if k.startswith(('PELVIS','FEMUR'))]
# Support max of named posterior group only (excluded fat), no inference of actual anatomical position.
def mx(ms):
 ar=np.stack([np.nan_to_num(materials[k],nan=-1e9) for k in ms]);q=ar.max(0);q[q<-1e8]=np.nan;return q
post=mx(muscle+bone)
deficit=np.where(np.isfinite(post)&np.isfinite(skin),np.maximum(post+.006-skin,0),0)
np.savez_compressed(P/'support-map.npz',x_m=x,z_m=z,T_posterior_y_m=skin,T_anterior_y_m=skinfront,L_named_support_y_m=post,clearance_deficit_m=deficit,**{k:materials[k] for k in muscle+bone})
region=(abs(x[:,None])<.15)&(z[None,:]>.77)&(z[None,:]<1.01)
r={'sources':{'T':hashlib.sha256((P.parent/'w139-body/candidate-T.npz').read_bytes()).hexdigest(),'L':hashlib.sha256((P.parent/'w137-body/candidate-L.npz').read_bytes()).hexdigest()},'grid_m':step,'clearance_hypothesis_mm':6,'region_columns':int(region.sum()),'support_defined_skin_columns':int((region&np.isfinite(post)&np.isfinite(skin)).sum()),'positive_deficit_columns':int((region&(deficit>0)).sum()),'max_clearance_deficit_mm':float(deficit[region].max()*1000),'named_groups':muscle+bone,'limitations':'L is fixed failed synthetic internal support, not ground truth. Posterior ray max and cell-box posterior face: sampling proxy, not full containment. Front/lateral incompatibility remains separately.'}
(P/'support-map.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
