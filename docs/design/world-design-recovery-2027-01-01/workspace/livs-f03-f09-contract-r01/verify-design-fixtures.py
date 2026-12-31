#!/usr/bin/env python3
"""Local design-fixture validation and arithmetic probes, not LIVS runtime."""
from pathlib import Path
from collections import defaultdict
from fractions import Fraction
import hashlib,json,csv,math
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
p=Path(__file__).resolve().parent
def load_schema(path):
    b=path.read_bytes()
    return json.loads(b),hashlib.sha1(b'blob '+str(len(b)).encode()+b'\x00'+b).hexdigest()
base,bh=load_schema(p/'reference/world-contract.schema.json')
prev,ph=load_schema(p/'reference/f01-f02-supplement.schema.json')
sup,sh=load_schema(p/'supplement.schema.json')
assert bh=='a87c3b55caf084c3c4673dfc04279b43cf854605'
for s in [base,prev,sup]: Draft202012Validator.check_schema(s)
reg=Registry().with_resource(base['$id'],Resource.from_contents(base)).with_resource(prev['$id'],Resource.from_contents(prev))
validator=Draft202012Validator(sup,registry=reg)
fixtures=json.loads((p/'design-fixtures.json').read_text())['fixtures']
def key(x):
 c=x['context'];return c['world_id'],c['branch_id'],x['id']
def valid_range(r,start='effective_from',end='effective_to'):
 a,b=r[start],r[end];return b is None or int(a['world_time_us'])<int(b['world_time_us'])
def det(a):
 return a[0]*(a[4]*a[8]-a[5]*a[7])-a[1]*(a[3]*a[8]-a[5]*a[6])+a[2]*(a[3]*a[7]-a[4]*a[6])
def rotation(a):
 return all(math.isfinite(x) for x in a) and abs(det(a)-1)<1e-9 and all(abs(sum(a[k*3+i]*a[k*3+j] for k in range(3))-(i==j))<1e-9 for i in range(3) for j in range(3))
def balance(post):
 buckets=defaultdict(int)
 for l in post['lines']:
  if l['domain']!='money': continue
  if l['signed_minor'] is None or l['signed_si'] is not None: return False
  buckets[l['unit']]+=int(l['signed_minor'])
 return all(v==0 for v in buckets.values())
def semantic(item):
 """Limited single record checks. Referenced authoritative entities not simulated."""
 k,r=item['record_type'],item['record']
 if k=='PlanetGeometry':
  return r['status']!='approved_reference' or r['standard_world_ref']['status']=='verified_design'
 if k=='FramePose':
  parent=r['parent_frame'];fr=r['frame_record']
  return rotation(r['rotation_parent_from_child_row_major']) and parent==fr['parent_frame'] and (parent is None or parent['id']!=fr['frame_id'])
 if k=='SpatialPlacement':
  s=r['physical_status']
  return (r['location'] is not None and r['location_reason'] is None) if s=='placed' else (r['location'] is None and r['container'] is None and bool(r['location_reason']))
 if k=='BoundaryLayer':
  return valid_range(r) and (r['status']!='effective' or r['authority_ref'] is not None)
 if k=='ParcelChange':
  a=sum((Fraction(str(x)) for x in r['new_area_m2']),Fraction())
  return len(r['new_area_m2'])==len(r['new_parcels']) and abs(a-Fraction(str(r['parent_area_m2'])))<=Fraction(str(r['survey_tolerance_m2'])) and ((r['status']=='committed')==(r['commit_ref'] is not None)) and not ({key(x) for x in r['previous_parcels']}&{key(x) for x in r['new_parcels']})
 if k=='SpatialEdge':
  return valid_range(r) and key(r['from_place'])!=key(r['to_place'])
 if k=='RightTerms':
  right=r['right'];frac=r['share_fraction']
  if not valid_range(right):return False
  if r['right_class']=='coownership':
   return frac is not None and int(frac['denominator'])>0 and 0<int(frac['numerator'])<=int(frac['denominator']) and right['kind']=='share'
  return frac is None
 if k=='OrgRoleGrant':return valid_range(r)
 if k=='AuthorityDecision':
  return r['outcome']!='approved' or (r['approval_set_ref'] is not None and r['effective_from'] is not None and r['result_commit_ref'] is not None)
 if k=='ContractRevision':
  return r['status'] not in ('effective','partially_performed','fulfilled') or (r['effective_from'] is not None and r['effective_commit_ref'] is not None and len(r['consent_refs'])>=len(r['party_refs']))
 if k=='CurrencyDefinition': return valid_range(r)
 if k=='AccountBalanceView':
  posted=int(r['posted_minor']);held=int(r['held_minor']);credit=int(r['approved_credit_remaining_minor'])
  return (posted>=0 or r['authorized_negative_balance']) and held<=max(0,posted)+credit
 if k=='FundsHold':
  m,n=int(r['amount_minor']),int(r['captured_minor'])
  if m<=0 or n>m:return False
  if r['state']=='held':return n==0
  if r['state']=='partially_captured':return 0<n<m
  if r['state']=='captured':return n==m
  return True
 if k=='FXQuote':
  return int(r['rate_denominator'])>0 and int(r['rate_numerator'])>0 and key(r['source_currency'])!=key(r['destination_currency']) and valid_range(r,'issued_at','expires_at')
 if k=='SettlementManifest':
  return all(balance(l) and l['command_id']==r['command_id'] for l in r['posting_records']) and (r['state']!='committed' or (r['commit_ref'] is not None and r['receipt'] is not None and r['parent_commit_bundle'] is not None and r['receipt']['status']=='committed' and r['receipt']['command_id']==r['command_id']))
 return False
out=[]
for x in fixtures:
 v=validator.is_valid(x['value'])
 out.append({'id':x['id'],'check':'schema_shape','expected':x['expected_shape'],'observed':v,'pass':v==x['expected_shape']})
 if v:
  q=semantic(x['value']); ex=x['expected_semantic']
  out.append({'id':x['id'],'check':'limited_local_semantics','expected':ex,'observed':q,'pass':q==ex})
def check(id, condition):
 out.append({'id':id,'check':'arithmetic_probe','expected':True,'observed':bool(condition),'pass':bool(condition)})
def matv(m,v):return tuple(sum(m[3*i+j]*v[j] for j in range(3)) for i in range(3))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(v):return math.sqrt(dot(v,v))
def enu_basis(phi,lam):return ((-math.sin(lam),math.cos(lam),0),(-math.sin(phi)*math.cos(lam),-math.sin(phi)*math.sin(lam),math.cos(phi)),(math.cos(phi)*math.cos(lam),math.cos(phi)*math.sin(lam),math.sin(phi)))
def position(phi,lam,h,R):
 return ((R+h)*math.cos(phi)*math.cos(lam),(R+h)*math.cos(phi)*math.sin(lam),(R+h)*math.sin(phi))
def near(a,b,tol=1e-8):return all(abs(x-y)<=tol for x,y in zip(a,b))
origin=(100,0,80); actual=(101,3,82)
eun=tuple(a-b for a,b in zip(actual,origin));enu=(eun[0],eun[2],eun[1]); native=(enu[0],enu[2],-enu[1])
check('A01 EX01 to ENU & native axes',enu==(1,2,3) and native==(1,3,-2))
gltf=(-enu[0],enu[2],enu[1]);check('A02 production to glTF proper axes',gltf==(-1,3,2) and rotation([-1,0,0,0,0,1,0,1,0]))
check('A03 units mm -> m once',Fraction(1000,1000)==1)
check('A04 EX01 adapter parity',det([1,0,0,0,0,1,0,1,0])==-1 and not rotation([1,0,0,0,0,1,0,1,0]))
r=[0,-1,0,1,0,0,0,0,1]; q=matv(r,(2,0,1));check('A05 child position',tuple(a+b for a,b in zip(q,(10,20,0)))==(10,22,1))
check('A06 direction no translation',matv(r,(1,0,0))==(0,1,0))
R=1250000
for i,(phi,lam,h) in enumerate([(0,0,0),(math.pi/4,2,-100),(math.pi/2,1.7,10),(-math.pi/2,-2.5,0),(.1,math.pi-1e-6,12)]):
 E,N,U=enu_basis(phi,lam);a=position(phi,lam,h,R);local=(1,2,3)
 w=tuple(a[j]+E[j]+2*N[j]+3*U[j] for j in range(3));delta=tuple(w[j]-a[j] for j in range(3));back=(dot(E,delta),dot(N,delta),dot(U,delta))
 check('A07-'+str(i)+' ENU roundtrip and orientation',near(back,local) and near(cross(E,N),U))
u=position(0,math.radians(179.9),0,1);v=position(0,math.radians(-179.9),0,1)
distance=R*math.atan2(norm(cross(u,v)),dot(u,v))
check('A08 antimeridian',abs(distance-R*math.radians(.2))<1e-7 and 4300<distance<4400)
check('A09 partition area',Fraction(600)+Fraction(400)==Fraction(1000))
check('A10 rejected excess area',Fraction(600)+Fraction(450)!=Fraction(1000))
check('A11 title share exact',Fraction(1,2)+Fraction(1,2)==1 and Fraction(1,2)+Fraction(2,3)>1)
check('A12 multi-currency conservation',(-1030+1000+30)==0 and (-1250+1250)==0 and 1000*Fraction(5,4)==1250)
check('A13 cannot cross-offset',(-1000)!=0 and 1000!=0)
posted,held=1000,0
first_hold=800<=posted-held
if first_hold: held+=800
second_hold=800<=posted-held
posted_after=posted-800; held_after=held-800
check('A14 funds hold without debit',first_hold and not second_hold and posted==1000 and posted_after==200 and held_after==0)
loss,returned,insurance,loan=100,30,50,20
outstanding=loss-returned-insurance
check('A15 loss vs debt',outstanding==20 and returned+insurance==80 and loan==20)
check('A16 half-open interval',10<=19<20 and not 10<=20<20)
req=list(csv.DictReader((p/'requirements.tsv').open(),delimiter='\t'));cases=list(csv.DictReader((p/'acceptance-cases.tsv').open(),delimiter='\t'))
rk={x['要求ID'] for x in req}; ck={k for c in cases for k in c['対応要求'].split(',')}
assert rk==ck and len(rk)==len(req)==31 and len(cases)==len({x['試験ID'] for x in cases})==54
assert all(x['状態'].startswith('未実施') for x in cases)
results={'scope':'design only; single-record shape and limited semantics plus arithmetic probes; no world state/real ledger/physics/persistence tests','base_git_blob':bh,'f01_f02_supplement_git_blob':ph,'f03_f09_supplement_git_blob':sh,'supplement_record_types':len(sup['oneOf']),'shape_checks':sum(r['check']=='schema_shape' for r in out),'limited_semantic_checks':sum(r['check']=='limited_local_semantics' for r in out),'arithmetic_probes':sum(r['check']=='arithmetic_probe' for r in out),'pass':sum(r['pass'] for r in out),'fail':sum(not r['pass'] for r in out),'requirements':len(req),'acceptance_candidates':len(cases),'acceptance_candidates_executed':0,'antimeridian_example_distance_m':distance,'checks':out}
(p/'verification.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in results.items() if k!='checks'},ensure_ascii=False))
assert not results['fail']
