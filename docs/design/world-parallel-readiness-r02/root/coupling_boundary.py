"""Check actual saved remap weights and protect Q01->F06 handoff scope.
No atmospheric state, land mass or water is generated."""
from pathlib import Path
import hashlib,json,copy
import numpy as np
from scipy.sparse import csr_matrix
P=Path(__file__).parent;C=P.parent/'climate'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
air=json.load(open(C/'TRACK-SUMMARY.json'));g=json.load(open(C/'GATES-FROZEN.json'))
assert air['global_qualified']==False and air['f06_qualified_rows_produced']==0
assert g['world_radii_m'][0]==1250000
rfiles=['remap-level2-q4.npz','remap-level3-q4.npz','remap-level4-q8.npz']
records=[];checks=[]
def check(n,e,a):checks.append(dict(name=n,expected=e,actual=a,passed=e==a))
for f in rfiles:
 z=np.load(P/f);shape=tuple(int(x) for x in z['shape']);Q=csr_matrix((z['weights'],z['indices'],z['indptr']),shape=shape)
 A=z['source_area_m2'];a=float(z['target_area_m2']);p=z['source_centers']
 rec={'source_grid_key':f'Q01-sphere-R1250000-level-{shape[1]}','source_mesh_code_sha256':sha(C/'run.py'),'source_mesh_config_sha256':sha(C/'GATES-FROZEN.json'),'target_grid_key':'R01-150x300-equal-area-z-descending-lon-ascending','target_orientation':'north_to_south,-pi_to_pi','source_cells':shape[1],'target_cells':shape[0],'radius_m':1250000,'source_area_m2':float(A.sum()),'target_area_m2':a*shape[0],'remap_weights_path':f,'remap_sha256':sha(P/f),'status':'DESIGN_DIAGNOSTIC_ONLY','scope':'scalar per unit area with area-integral consistency; not energy, vector momentum, daily weather, free atmospheric input or supply'}
 records.append(rec)
 check(f+' source_radius_area',True,abs(rec['source_area_m2']-4*np.pi*1250000**2)/(4*np.pi*1250000**2)<1e-12)
 check(f+' target_area',True,abs(rec['target_area_m2']-4*np.pi*1250000**2)/(4*np.pi*1250000**2)<1e-12)
 check(f+' exact_row_unit',True,np.max(abs(Q@np.ones(shape[1])-1))<1e-10)
 check(f+' column_unit',True,np.max(abs(np.asarray(Q.sum(0)).ravel()*a-A)/A)<1e-9)
 check(f+' positive',True,np.min(Q.data)>=-1e-12)
# Request must bind exact metadata. Candidate scope only.
def admit(rec,req):
 for k in ['source_grid_key','source_mesh_code_sha256','source_mesh_config_sha256','target_grid_key','target_orientation','radius_m','remap_sha256']:
  if req[k]!=rec[k]:return 'MISMATCH_'+k
 if req['quantity_semantics']!='scalar_per_area':return 'UNQUALIFIED_FIELD'
 if req['purpose']!='diagnostic':return 'UNQUALIFIED_F06'
 return 'DIAGNOSTIC_ONLY'
r=records[-1];req=copy.deepcopy(r);req.update(quantity_semantics='scalar_per_area',purpose='diagnostic')
check('matching bounded diagnostic','DIAGNOSTIC_ONLY',admit(r,req))
for k,v in [('source_grid_key','other'),('target_grid_key','old-56-day-or-other-grid'),('target_orientation','south_to_north'),('radius_m',6371220),('source_mesh_code_sha256','0'*64),('source_mesh_config_sha256','0'*64),('remap_sha256','0'*64)]:
 q=copy.deepcopy(req);q[k]=v;check('reject '+k,'MISMATCH_'+k,admit(r,q))
for k,v,rs in [('quantity_semantics','vector_momentum','UNQUALIFIED_FIELD'),('quantity_semantics','temperature_as_conserved_enthalpy','UNQUALIFIED_FIELD'),('purpose','actual_f06','UNQUALIFIED_F06'),('purpose','actual_supply','UNQUALIFIED_F06')]:
 q=copy.deepcopy(req);q[k]=v;check('reject '+v,rs,admit(r,q))
for c in checks:c['actual']=bool(c['actual']) if isinstance(c['actual'],np.bool_) else c['actual'];c['passed']=bool(c['passed'])
out={'source_q01_status':air['qualification'],'status':'NO_QUALIFIED_F06_OUTPUT','mapping_records':records,'checks':checks,'pass':sum(c['passed'] for c in checks),'fail':sum(not c['passed'] for c in checks),'actual_F06_output_rows':0,'actual_supply_admissions':0,'product_authorization':False}
(P/'COUPLING-BOUNDARY.json').write_text(json.dumps(out,indent=2)+'\n')
print(out['pass'],out['fail']);assert all(c['passed'] for c in checks)
