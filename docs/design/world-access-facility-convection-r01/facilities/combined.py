from build import *
P0=pathlib.Path(__file__).resolve().parent
d=json.load(open(P0/'facility-baseline.json')); orig=json.load(open(P0/'narrow-alternatives.json'))
pathdoc=json.load(open(P/'w124-access/network-candidate.json'))
changes=[]
for x in T['pilots']:
 if x['hub_id'] not in ['N18-U04','N21-U05']:continue
 rows=[r for r in d['facilities'] if r['hub_id']==x['hub_id']]
 paths=next(r['added_edges'] for r in pathdoc['pilots'] if r['hub_id']==x['hub_id'] and r['terrain']=='Hstrict')
 lines=[(a,b) for e in paths if e['geometry_pass'] for a,b in zip(e['points_xyz_m'],e['points_xyz_m'][1:])]
 nn={n['id']:n for n in x['nodes']}
 frozen=[r for r in rows if r['pass'] and not path_hits(r['placement']['bbox_m'],lines)]
 used=[box for r in frozen for box in (r['placement']['bbox_m'],r['placement']['approach_bbox_m'])]
 for r in rows:
  if r in frozen:continue
  before=r['pass'];f=r['original_budget'];role=r['role']
  options=[]
  # Baseline geometrically passed but path crossing: reroute within same node parcel first.
  for variant in ([False,True] if before else [True]):
   lay=layout(role,f['concurrent'],f['persons_h'],one_row=variant);s,rej=site(x,nn[r['node_id']],lay,used,lines);options.append({'layout_variant':lay['layout_variant'],'passed':bool(s),'rejections':rej})
   if s:break
  r['combined_options']=options
  r['layout']=lay;r['placement']=s;r['pass']=r['geometry_screen_pass']=bool(s)
  cap=f.copy() if s else {'persons_h':0,'concurrent':0};r['conditional_capacity']=cap;r['persons_h']=cap['persons_h'];r['concurrent']=cap['concurrent']
  r['unresolved_reason']=None if s else 'no candidate under footprint/formation/ramp and reserved selected corridor screens'
  r['service_requirements']['peak_connected_electric_kw_design']=round(lay['gross_area_m2']*.055+(3 if role=='CLINIC' else 0),2)
  if s:used.extend([s['bbox_m'],s['approach_bbox_m']])
  changes.append({'hub_id':r['hub_id'],'facility_id':r['facility_id'],'baseline_pass':before,'combined_pass':bool(s),'layout_variant':lay['layout_variant'],'options':options})
  print(r['hub_id'],r['facility_id'],before,bool(s),flush=True)
 for r in rows:
  if r['pass']: assert not path_hits(r['placement']['bbox_m'],lines)
d['status']+=' Combined selected ramp/stair corridor bounding-box collision screen and single-loaded alternatives; baseline preserved separately.'
d['original_roles_staffing']=orig['original_roles_staffing']
d['combined_changes']=changes
d['source_sha256']['w124-access/network-candidate.json']=sha(P/'w124-access/network-candidate.json')
d['source_sha256']['facility-baseline.json']=sha(P0/'facility-baseline.json')
out=d['facilities']
for r in out:r['service_requirements']['staff_by_role']=r['layout']['staff_by_role']
d['summary'].update({'screen_pass_count':sum(r['pass'] for r in out),'conditional_gate_h':sum(r['persons_h'] for r in out),'conditional_concurrent':sum(r['concurrent'] for r in out)})
(P0/'facility-candidates.json').write_text(json.dumps(d,indent=2));print(d['summary'])
