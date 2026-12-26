from build import *
bp=pathlib.Path(__file__).with_name('facility-candidates.json');d=json.loads(bp.read_text())
alt=[]
for x in T['pilots']:
 if x['hub_id'] not in ['N18-U04','N21-U05']:continue
 nn={n['id']:n for n in x['nodes']}; rr=[r for r in d['facilities'] if r['hub_id']==x['hub_id']]
 used=[box for r in rr if r['pass'] for box in (r['placement']['bbox_m'],r['placement']['approach_bbox_m'])]
 for r in rr:
  if r['pass']:continue
  f=r['original_budget'];lay=layout(r['role'],f['concurrent'],f['persons_h'],one_row=True)
  s,rejs=site(x,nn[r['node_id']],lay,used)
  if s:used.extend([s['bbox_m'],s['approach_bbox_m']])
  alt.append({'hub_id':r['hub_id'],'facility_id':r['facility_id'],'node_id':r['node_id'],'role':r['role'],'opening_min':r['opening_min'],'layout':lay,'placement':s,'pass':bool(s),'geometry_screen_pass':bool(s),'conditional_capacity':f if s else {'persons_h':0,'concurrent':0},'persons_h':f['persons_h'] if s else 0,'concurrent':f['concurrent'] if s else 0,'rejection_counts':rejs,'operating_capacity_verified':False,'actual_certified_capacity':None,'same_original_budget':True,'operational_assumption':'same staff/equipment and utility assumptions; no measured buildings'})
  print(r['hub_id'],r['facility_id'],lay['length_m'],lay['width_m'],bool(s),flush=True)
original=[]
for aa in A:
 if aa['hub_id'] not in ['N18-U04','N21-U05']:continue
 for f in aa['facility_allocations']:
  if '@' in f['id']:continue
  if f['role']=='TRANSIT':
   original.append({'hub_id':aa['hub_id'],'facility_id':f['id'],'role':f['role'],'original_budget':{'persons_h':f['persons_h'],'concurrent':f['concurrent']},'staff_by_role':None,'staff_minimum_unknown':True,'operating_capacity_verified':False,'note':'external transit operations not modeled; preserve original role, no fabricated staff'})
  elif f['concurrent'] and f['persons_h']:
   lay=layout(f['role'],f['concurrent'],f['persons_h'])
   original.append({'hub_id':aa['hub_id'],'facility_id':f['id'],'role':f['role'],'original_budget':{'persons_h':f['persons_h'],'concurrent':f['concurrent']},'staff_by_role':lay['staff_by_role'],'staff_required_simultaneous':lay['staff_required_simultaneous'],'operating_capacity_verified':False,'note':'same program sizing assumptions for original frozen facility budget; no geometric verification'})
  else:
   original.append({'hub_id':aa['hub_id'],'facility_id':f['id'],'role':f['role'],'original_budget':{'persons_h':f['persons_h'],'concurrent':f['concurrent']},'staff_required_simultaneous':0,'staff_by_role':{},'operating_capacity_verified':False,'note':'no capacity allocated in W123 split; do not synthesize staff'})
out={'status':'Independent narrow single-loaded variant test for 5 failed double-loaded; accepted baseline candidate footprints retained, no reallocation or certified operation. Original facility roles staffing are conditional program minima, external transport staffing unknown.','source_sha256':sha(bp),'failed_baseline_count':len(alt),'alternative_geometry_pass_count':sum(r['pass'] for r in alt),'facilities':alt,'original_roles_staffing':original}
pathlib.Path(__file__).with_name('narrow-alternatives.json').write_text(json.dumps(out,indent=2))
