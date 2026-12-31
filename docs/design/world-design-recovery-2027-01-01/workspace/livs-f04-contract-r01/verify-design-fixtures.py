#!/usr/bin/env python3
"""F04 design-only static/nominal checks, not a physics solver or game runtime."""
from pathlib import Path
from fractions import Fraction
import hashlib,json,csv,math
from jsonschema import Draft202012Validator
from referencing import Registry,Resource
p=Path(__file__).resolve().parent
def schema(path):
 b=path.read_bytes();return json.loads(b),hashlib.sha1(b'blob '+str(len(b)).encode()+b'\x00'+b).hexdigest()
base,bh=schema(p/'reference/world-contract.schema.json')
s1,h1=schema(p/'reference/f01-f02-supplement.schema.json')
s3,h3=schema(p/'reference/f03-f09-supplement.schema.json')
s4,h4=schema(p/'supplement.schema.json')
assert (bh,h1,h3)==('a87c3b55caf084c3c4673dfc04279b43cf854605','c5a718f75d6f038a61ea9e2fefee249a3cca3af0','9a672f6dfe16d12ca3040606be083d894b1eb45e')
reg=Registry()
for s in [base,s1,s3,s4]:
 Draft202012Validator.check_schema(s)
 if s is not s4:reg=reg.with_resource(s['$id'],Resource.from_contents(s))
validator=Draft202012Validator(s4,registry=reg)
fixtures=json.loads((p/'design-fixtures.json').read_text())['fixtures']
def key(ref):
 c=ref['context'];return c['world_id'],c['branch_id'],ref['id']
def q(x):return Fraction(str(x))
def xyz(o):return [o['x_m'],o['y_m'],o['z_m']]
def physical_mass(term):
 basis=term['basis'];m=term['mass_kg']
 if basis=='volume_density':
  if term['volume_m3'] is None or term['density_kg_m3'] is None or m is None or term['area_m2'] is not None or term['areal_density_kg_m2'] is not None:return None
  expected=q(term['volume_m3'])*q(term['density_kg_m3'])
 elif basis=='area_density':
  if term['area_m2'] is None or term['areal_density_kg_m2'] is None or m is None or term['volume_m3'] is not None or term['density_kg_m3'] is not None:return None
  expected=q(term['area_m2'])*q(term['areal_density_kg_m2'])
 elif basis=='known_mass':
  if m is None or any(term[k] is not None for k in ('volume_m3','density_kg_m3','area_m2','areal_density_kg_m2')):return None
  expected=q(m)
 else:return None
 return expected if expected==q(m) else None
def compatible_units(value,u,capacity,c):
 if u==c:
  if u=='item' and (q(value).denominator!=1 or q(capacity).denominator!=1):return False
  return q(value)<=q(capacity)
 if u=='mL' and c=='L':return q(value)/1000<=q(capacity)
 if u=='L' and c=='mL':return q(value)*1000<=q(capacity)
 return False
def semantic(v):
 """Limited single-record and arithmetic meaning checks; no authoritative references."""
 k,r=v['record_type'],v['record']
 if k=='MaterialDefinition':
  expected_units={'density':'kg/m3','areal_density':'kg/m2','thickness':'m','friction_coefficient':'1','elastic_modulus':'Pa','thermal_conductivity':'W/(m*K)','moisture_fraction':'1'}
  for a in r['properties']:
   if a['kind'] in expected_units and a['unit']!=expected_units[a['kind']]:return False
   if a['evidence']=='unknown':
    if a['value'] is not None or not a['unknown_reason']:return False
    continue
   if a['value'] is None or a['unknown_reason'] is not None:return False
   v=a['value']
   if a['kind'] in ('density','areal_density','thickness') and v<=0:return False
   if a['kind'] in ('friction_coefficient','elastic_modulus','thermal_conductivity','moisture_fraction') and v<0:return False
   if a['kind']=='moisture_fraction' and v>1:return False
   if a['minimum_valid'] is not None and v<a['minimum_valid']:return False
   if a['maximum_valid'] is not None and v>a['maximum_valid']:return False
  return True
 if k=='ObjectDesignBinding':
  return r['scope']!='abstract_equipment' or r['physical_model_scope']=='external_envelope_only'
 if k=='MassBreakdown':
  ids=[x['term_id'] for x in r['terms']];comps=[key(x['component_ref']) for x in r['terms'] if x['component_ref']]
  if len(set(ids))!=len(ids) or len(set(comps))!=len(comps):return False
  vals=[physical_mass(x) for x in r['terms']]
  if r['status']=='incomplete':return r['total_mass_kg'] is None and r['center_of_mass_m'] is None
  if any(x is None for x in vals) or any(x['centroid_local_m'] is None for x in r['terms']):return False
  sm=sum(vals,Fraction())
  if sm<=0 or r['total_mass_kg'] is None or r['center_of_mass_m'] is None or sm!=q(r['total_mass_kg']):return False
  center=[sum((m*q(x['centroid_local_m'][a]) for m,x in zip(vals,r['terms'])),Fraction())/sm for a in ('x_m','y_m','z_m')]
  return all(abs(float(a)-b)<1e-12 for a,b in zip(center,xyz(r['center_of_mass_m'])))
 if k=='ComponentSlot':return r['nonhazardous_scope']=='civilian'
 if k=='PartInstallation':
  if r['state']=='installed':return r['part'] is not None and r['pose_ref'] is not None and r['authority_commit'] is not None and key(r['body'])!=key(r['part'])
  if r['state']=='empty':return r['part'] is None
  return True
 if k=='ArticulationState':
  return r['scope']=='civilian' and r['minimum']<=r['actual_value']<=r['maximum'] and (r['kind']!='hinge' or r['unit']=='rad') and (r['kind']!='slider' or r['unit']=='m')
 if k=='ContactAssessment':
  start,end=int(r['start']['world_time_us']),int(r['end']['world_time_us'])
  if end<start or (r['query_kind']=='swept' and end<=start):return False
  if key(r['object_a'])==key(r['object_b']):return False
  gap=r['signed_gap_m'];s=r['classification']
  return (s=='unknown' and gap is None) or (gap is not None and ((s=='separated' and gap>0) or (s=='touching' and gap==0) or (s=='penetrating' and gap<0)))
 if k=='StorageAssessment':
  if key(r['item'])==key(r['container']):return False
  if r['result']!='compatible_candidate':return True
  return (r['opening_assessment']==r['shape_assessment']=='fits' and r['item_mass_kg'] is not None and q(r['current_payload_kg'])+q(r['item_mass_kg'])<=q(r['max_payload_kg']) and all(a<=b for a,b in zip(xyz(r['oriented_item_extent_m']),xyz(r['internal_extent_m']))))
 if k=='ContentState':
  return compatible_units(r['quantity'],r['unit'],r['usable_capacity'],r['capacity_unit']) and (r['quantity']==0 or r['content_design'] is not None)
 if k=='ObjectCondition':
  fs=[a['facet'] for a in r['facets']];return len(fs)==len(set(fs))
 if k=='AffordanceBoundary':return r['state'] in ('candidate','available_if_conditions','unavailable','unknown')
 if k=='SupplyPort':return r['state']!='connected' or r['network_connection'] is not None
 if k=='ObjectOperationManifest':
  ids=[key(x) for x in r['expected_revisions']]
  if len(ids)!=len(set(ids)):return False
  if r['scope']=='abstract_equipment' and r['kind'] not in ('move','attach','detach','abstract_game_state'):return False
  return r['state']!='committed' or (r['receipt'] is not None and r['commit_bundle'] is not None and r['receipt']['status']=='committed')
 return False
out=[]
for x in fixtures:
 valid=validator.is_valid(x['value'])
 out.append({'id':x['id'],'check':'schema_shape','expected':x['expected_shape'],'observed':valid,'pass':valid==x['expected_shape']})
 if valid:
  got=semantic(x['value']);ex=x['expected_semantic']
  out.append({'id':x['id'],'check':'limited_local_semantics','expected':ex,'observed':got,'pass':got==ex})
def check(id,ok):
 out.append({'id':id,'check':'nominal_arithmetic','expected':True,'observed':bool(ok),'pass':bool(ok)})
check('A01 nominal volume mass',q(.004)*500==2)
check('A02 nominal thin sheet mass',q(.5)*q(.2)==q(.1))
check('A03 hollow envelope different material volume',q(.2)*q(.2)*q(.1)==q(.004) and q(.001)!=q(.004))
masses=[2,1,1];xs=[q(0),q(.6),q(.2)]
check('A04 mass sum and horizontal centroid',sum(masses)==4 and sum(m*x for m,x in zip(masses,xs))/sum(masses)==q(.2))
check('A05 unit once',q(500)/1000==q(.5))
# Pure 1D illustrative support/sweep geometry (not physical dynamics).
support_x=(-1,1);support_y=(-1,1)
def in_rect(x,y):return support_x[0]<=x<=support_x[1] and support_y[0]<=y<=support_y[1]
check('A06 static projection toy case',in_rect(.2,.3) and not in_rect(1.2,0))
obstacle=(-.1,.1);start,end=-1,1
inside=lambda x: obstacle[0]<=x<=obstacle[1]
check('A07 1D endpoints not enough',not inside(start) and not inside(end) and start<obstacle[0]<obstacle[1]<end)
check('A08 volume insufficient for specific oriented fit',q(.3)*q(.3)*q(.3)<q(.5)*q(.5)*q(.5) and q(.3)>q(.2))
check('A09 payload capacity',q(1)+q(.5)<=10 and q(10)+q(.5)>10)
check('A10 liquid mL to L',compatible_units(500,'mL',.6,'L') and not compatible_units(700,'mL',.6,'L'))
check('A11 incompatible mass and volume absent density',not compatible_units(1,'kg',2,'L'))
check('A12 quantity transfer',500-200+200==500 and 500-200==300)
check('A13 nominal material split',q(1.5)+q(.4)+q(.1)==2)
check('A14 no duplicated item count',len({'obj:A','obj:B'})==2 and len({'obj:A','obj:A'})==1)
requirements=list(csv.DictReader((p/'requirements.tsv').open(),delimiter='\t'));cases=list(csv.DictReader((p/'acceptance-cases.tsv').open(),delimiter='\t'))
req={x['要求ID'] for x in requirements};covered={k for c in cases for k in c['対応要求'].split(',')}
assert req==covered and len(req)==len(requirements)==22
assert len(cases)==len({x['試験ID'] for x in cases})==44 and all(x['状態'].startswith('未実施') for x in cases)
res={'scope':'design only; shapes and bounded local meaning, nominal arithmetic; not physics runtime/structural strength/Win64','base_git_blob':bh,'f01_f02_git_blob':h1,'f03_f09_git_blob':h3,'f04_git_blob':h4,'supplement_records':len(s4['oneOf']),'shape_checks':sum(x['check']=='schema_shape' for x in out),'limited_semantic_checks':sum(x['check']=='limited_local_semantics' for x in out),'arithmetic_probes':sum(x['check']=='nominal_arithmetic' for x in out),'pass':sum(x['pass'] for x in out),'fail':sum(not x['pass'] for x in out),'requirements':len(req),'acceptance_candidates':len(cases),'acceptance_candidates_executed':0,'checks':out}
(p/'verification.json').write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in res.items() if k!='checks'},ensure_ascii=False))
assert res['fail']==0
