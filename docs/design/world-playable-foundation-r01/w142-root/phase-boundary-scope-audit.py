"""Negative scope probe: standalone numerical operator is not an unrestricted finite-input validator."""
import importlib.util,pathlib,json,numpy as np,warnings
p=pathlib.Path('w142-climate/coupled-ice.py')
spec=importlib.util.spec_from_file_location('phase_audit',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
rows=[]
for W,H,B in [(1e308,1e308,0.),(1.,1e308,0.),(20.,-3340000.,0.)]:
 try:
  with warnings.catch_warnings(record=True) as w:
   warnings.simplefilter('always')
   t,l,i=m.phase(W,H,B);out=m.reconstruct(t,l,i,B);val=[float(t),float(l),float(i)]
  ok=bool(np.all(np.isfinite(val)) and np.isfinite(out) and abs(out-H)<=max(1.,abs(H))*1e-12 and 0<=val[1]<=W and 0<=val[2]<=W)
  rows.append({'input':[W,H,B],'output':val,'reconstructed':float(out) if np.isfinite(out) else None,'closure_pass':ok,'warnings':[str(x.message) for x in w]})
 except Exception as e:rows.append({'input':[W,H,B],'rejected':str(e)})
json.dump({'scope':'Synthetic intended range annual results unaffected; extremes are outside meaningful physical domain. No unrestricted phase function certification: extreme finite input must be bounded/rejected before future broader use.','rows':rows},open('w142-root/phase-boundary-scope-audit.json','w'),indent=2,allow_nan=False)
print(rows)
