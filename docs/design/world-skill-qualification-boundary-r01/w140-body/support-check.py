"""Re-ray actual U/V on exact same xz reference samples, compare local named-support clearance."""
import pathlib,numpy as np,json,vtk
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
P=pathlib.Path(__file__).resolve().parent
s=np.load(P/'support-map.npz');x=s['x_m'];z=s['z_m'];skin=s['T_posterior_y_m'];post=s['L_named_support_y_m'];ref=s['clearance_deficit_m']
region=(abs(x[:,None])<.15)&(z[None,:]>.77)&(z[None,:]<1.01)
defined=region&np.isfinite(post)&np.isfinite(skin)
out={}
def stats(a):
 d=np.maximum(post+.006-a,0)
 actual=np.maximum(post-a,0)
 return {'target_deficit_columns':int((defined&(d>0)).sum()),'support_beyond_skin_columns':int((defined&(actual>0)).sum()),'max_target_deficit_mm':float(np.nanmax(np.where(defined,d,np.nan))*1000),'mean_target_deficit_mm':float(np.nanmean(np.where(defined,d,np.nan))*1000),'sum_deficit_ml_proxy':float(np.nansum(np.where(defined,d,np.nan))*.005**2*1e6),'mean_skin_y_change_mm':float(np.nanmean(np.where(defined,a-skin,np.nan))*1000),'max_skin_y_change_mm':float(np.nanmax(np.where(defined,a-skin,np.nan))*1000)}
out['T']=stats(skin);new={}
for m in 'UV':
 d=np.load(P/f'candidate-{m}.npz');v=d['exterior_v'];f=d['exterior_f']
 pts=vtk.vtkPoints();pts.SetData(numpy_to_vtk(v,deep=True));poly=vtk.vtkPolyData();poly.SetPoints(pts);ca=vtk.vtkCellArray();cell=np.c_[np.full(len(f),3,dtype=np.int64),f.astype(np.int64)];ca.SetCells(len(f),numpy_to_vtkIdTypeArray(cell.ravel(),deep=True));poly.SetPolys(ca)
 loc=vtk.vtkOBBTree();loc.SetDataSet(poly);loc.BuildLocator();p=vtk.vtkPoints();ids=vtk.vtkIdList();a=skin.copy()
 for i,j in np.argwhere(defined):
  p.Reset();ids.Reset();loc.IntersectWithLine((x[i],.35,z[j]),(x[i],-.35,z[j]),p,ids)
  if p.GetNumberOfPoints():a[i,j]=max(p.GetPoint(k)[1] for k in range(p.GetNumberOfPoints()))
  else:a[i,j]=np.nan
 out[m]=stats(a);new[m]=a
(P/'support-check.json').write_text(json.dumps(out,indent=2)+'\n');np.savez_compressed(P/'support-check.npz',U_posterior_y_m=new['U'],V_posterior_y_m=new['V'])
print(out)
