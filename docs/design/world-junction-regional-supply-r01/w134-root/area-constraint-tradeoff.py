"""Discrete Pareto diagnostic for P0 fixed scalar area anchors.
No anatomical shape or revised acceptance criterion. All units m, m²."""
import numpy as np,csv,json,hashlib
from scipy.optimize import linprog
from pathlib import Path
P=Path(__file__).resolve().parent;W=P.parent
source=W/'w132-body/results.json'
if not source.exists():source=W.parent/'world-reference-production-evidence-r01'/'w132-body/results.json'
raw=source.read_bytes();d=json.loads(raw)['scalar'];anchorz=np.array(d['anchor_z_m']);anchora=np.array(d['anchor_area_m2'])
assert np.allclose(anchorz,[.95,1.015,1.08]); assert np.allclose(anchora,[.044,.08799785610153493,.05])
# Relative to m2, minimize bound on |A''|, finite differences of sample positions.
N=261;zz=np.linspace(anchorz[0],anchorz[-1],N);h=zz[1]-zz[0];i0=N//2
ref=np.interp(zz,anchorz,anchora)
# rescale area to cm2 and position to mm for LP conditioning
r=ref*1e4;hs=h*1000
eq=[];rhs=[]
for i,v in zip([0,i0,N-1],anchora*1e4):
 x=np.zeros(N+1);x[i]=1;eq.append(x);rhs.append(v)
for a,b in [(0,i0),(i0,N-1)]:
 x=np.zeros(N+1);x[a:b+1]=hs;x[a]=x[b]=hs/2
 eq.append(x);rhs.append(float(x[:N]@r))
# |A_(i-1)-2A_i+A_(i+1)|/h² <= K
ub=[]
for i in range(1,N-1):
 x=np.zeros(N+1);x[i-1]=1;x[i]=-2;x[i+1]=1
 for sign in (1,-1):
  y=sign*x.copy();y[-1]=-hs**2;ub.append(y)
obj=np.zeros(N+1);obj[-1]=1
results=[];curves=[]
checks=[]
def ck(name,v):checks.append({'id':name,'pass':bool(v)});assert v,name
for tol in [0,.0005,.001,.0025,.005,.01,.02,.03,.05]:
 bounds=[(v*(1-tol),v*(1+tol)) for v in r]+[(0,None)]
 sol=linprog(obj,A_ub=np.array(ub),b_ub=np.zeros(len(ub)),A_eq=np.array(eq),b_eq=np.array(rhs),bounds=bounds,method='highs')
 ck(f'LP feasible tol {tol}',sol.success)
 vals=sol.x[:-1];curv=np.diff(vals,2)/hs**2
 max_rel=np.max(abs(vals-r)/r)
 eqerr=np.max(abs(np.array(eq)@sol.x-np.array(rhs)))
 ck(f'anchors/half-integrals {tol}',eqerr<1e-5)
 ck(f'area bound {tol}',max_rel<=tol+1e-9)
 ck(f'curvature objective {tol}',np.max(np.abs(curv))<=sol.x[-1]+1e-6)
 # area cm² per mm² ×10000 => m²/m²
 results.append({'area_tolerance_pct':tol*100,'max_area_relative_deviation_pct':float(max_rel*100),
  'max_discrete_second_derivative_m2_per_m2':float(np.max(np.abs(curv))*100),
  'central_left_slope_m2_per_m':float((vals[i0]-vals[i0-1])/hs*.1),
  'central_right_slope_m2_per_m':float((vals[i0+1]-vals[i0])/hs*.1),
  'half_volume_error_mL':float(max(abs(np.array(eq)[3:]@sol.x-np.array(rhs)[3:]))*.1),
  'constraint_scope':'scalar discrete diagnostic; not G2a acceptance'})
 # conversion: cm²*mm = 0.1 mL
 for z,v,baseval in zip(zz,vals,r):curves.append({'area_tolerance_pct':tol*100,'height_mm':z*1000,'candidate_area_cm2':float(v),'linear_reference_area_cm2':float(baseval)})
ck('loosening admissible deviation never increases optimum',all(a['max_discrete_second_derivative_m2_per_m2']+1e-3>=b['max_discrete_second_derivative_m2_per_m2'] for a,b in zip(results,results[1:])))
left=(anchora[1]-anchora[0])/(anchorz[1]-anchorz[0]);right=(anchora[2]-anchora[1])/(anchorz[2]-anchorz[1])
ck('strict piecewise linear not C1 at center',abs(left-right)>1)
# Mean value theorem for same equally spaced knots, assuming continuous twice-differentiable A.
lower=abs(anchora[2]-2*anchora[1]+anchora[0])/(anchorz[1]-anchorz[0])**2
ck('necessary continuous second derivative lower bound >0',lower>0)
out={'status':'scalar_constraint_diagnostic_only','fixed_parent':'45781b1303f221d1689632aa636aaeecbb51374d',
'source_sha256':hashlib.sha256(raw).hexdigest(),'anchors_z_m':anchorz.tolist(),'anchors_area_m2':anchora.tolist(),
'sampling_step_m':float(h),'exact_linear_left_slope':float(left),'exact_linear_right_slope':float(right),
'exact_linear_slope_jump':float(abs(right-left)),'necessary_C2_somewhere_abs_A_second_derivative_lower_bound':float(lower),
'results':results,'checks':checks,'passed':len(checks),
'limits':['discrete 0.5mm scalar area constraints, not actual contour curvature or mesh normals','0.1% and other tolerances are hypothetical sensitivity settings; not adopted revised design thresholds','exact centered area and per-half integral fixed; no claim that a 3D mesh with all tissue bounds exists','continuous C2 lower bound follows equal-spaced second divided difference; discrete optimizer does not certify global anatomical feasibility']}
(P/'area-constraint-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
for rows,name in [(results,'area-constraint-pareto.csv'),(curves,'area-constraint-curves.csv')]:
 with open(P/name,'w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print('checks',len(checks),'slope jump',abs(right-left),'lower',lower)
for x in results:print(x)
