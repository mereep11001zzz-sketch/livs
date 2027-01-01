"""A read-only boundary oracle between design source records and live consumers.
No production authority is instantiated. Production-like tests are manufactured."""
from pathlib import Path
import json, math, hashlib, copy
P=Path(__file__).parent
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()
PERIODS={'monthly_integral','monthly_mean','stock_mean','state_endpoint','fixed_dimension','fixture_only'}
STATUS={'diagnostic_only','design_candidate','qualified_runtime'}
USES={'diagnostic','representative_design','actual_supply','actual_life'}
class EvidenceError(Exception):pass
def validate(e):
 try:
  if e['status'] not in STATUS or e['aggregation'] not in PERIODS:return 'SEMANTICS'
  if not e['record_key'] or not e['source_commit'] or not e['source_path'] or not e['kind']:return 'IDENTITY_REQUIRED'
  h=e['source_sha256']
  if len(h)!=64 or any(c not in 'abcdef0123456789' for c in h):return 'SOURCE_HASH'
  if e['value'] is None:
   if not e['missing_reason']:return 'MISSING_REASON'
  elif isinstance(e['value'],bool) or not isinstance(e['value'],(int,float)) or not math.isfinite(e['value']):return 'FINITE_VALUE'
  if not e['unit']:return 'UNIT'
  if e['aggregation'].startswith('monthly') or e['aggregation']=='stock_mean':
   t=e['interval']
   if not isinstance(t,list) or len(t)!=2 or any(not isinstance(v,int) or isinstance(v,bool) for v in t) or t[0]<0 or t[1]<=t[0] or t[1]>31536000:return 'INTERVAL'
  if 'world_binding' not in e or 'version_key' not in e:return 'CONTEXT'
  if e['value'] is None and e['status']=='qualified_runtime':return 'MISSING_VALUE'
 except (KeyError,TypeError,ValueError):return 'SHAPE'
 return 'OK'
def admit(e,req,verified_sources,external_attestations):
 if req['use'] not in USES:return 'USE_UNKNOWN'
 k=validate(e)
 if k!='OK':return k
 source=(e['source_commit'],e['source_path'],e['source_sha256'])
 if source not in verified_sources:return 'SOURCE_UNVERIFIED'
 if e['record_key']!=req['record_key']:return 'RECORD_MISMATCH'
 if e['version_key']!=req['version_key']:return 'VERSION_MISMATCH'
 if e['unit']!=req['unit']:return 'UNIT_MISMATCH'
 if e['aggregation']!=req['aggregation']:return 'AGGREGATION_MISMATCH'
 if e.get('interval')!=req.get('interval'):return 'INTERVAL_MISMATCH'
 if e['value'] is None:return 'NO_VALUE_DIAGNOSTIC' if req['use']=='diagnostic' else 'MISSING_VALUE'
 if req['use']=='diagnostic':return 'DESIGN_DIAGNOSTIC_ONLY'
 if req['use']=='representative_design':
  return 'DESIGN_FIXTURE_ONLY' if e['status']=='design_candidate' and e['aggregation'] in {'fixed_dimension','fixture_only'} else 'DESIGN_KIND_MISMATCH'
 if e['status']!='qualified_runtime':return 'NOT_QUALIFIED'
 if not e['world_binding'] or e['world_binding']!=req['world_binding']:return 'WORLD_BINDING_REQUIRED'
 # Scope-specific external attestation from authority, not supplied by a row.
 att=external_attestations.get(digest(e))
 if not att:return 'ATTESTATION_UNRESOLVED'
 if req['use'] not in att['uses'] or not att.get('required_gates_pass'):return 'CAPABILITY_UNVERIFIED'
 if att['world_binding']!=req['world_binding'] or att['version_key']!=req['version_key']:return 'ATTESTATION_SCOPE'
 for check in req['dependencies']:
  if check not in att['dependencies']:return 'DEPENDENCY_UNRESOLVED'
 return 'AUTHORIZED_IN_TEST_ORACLE' # actual registry is empty in this research
def request(e,use,**kw):
 return dict(use=use,record_key=e['record_key'],version_key=e['version_key'],unit=e['unit'],aggregation=e['aggregation'],interval=e.get('interval'),world_binding=e['world_binding'],dependencies=[],**kw)
def tests():
 # Manufactured fixture only, not national world facts.
 e={'kind':'generated_runoff','record_key':['fixture_run','fixture_country',0,2678400],'source_commit':'synthetic','source_path':'manufactured','source_sha256':'a'*64,'status':'diagnostic_only','aggregation':'monthly_integral','interval':[0,2678400],'value':1.0,'unit':'m3','missing_reason':None,'version_key':'geography:fixture','world_binding':None}
 src={(e['source_commit'],e['source_path'],e['source_sha256'])};q=request(e,'diagnostic')
 results=[]
 def check(name,exp,ev=e,req=q,sources=src,att=None):
  got=admit(ev,req,sources,att or {});results.append(dict(name=name,expected=exp,observed=got,passed=got==exp))
 check('valid diagnostic','DESIGN_DIAGNOSTIC_ONLY')
 check('candidate cannot be supply','NOT_QUALIFIED',req=request(e,'actual_supply'))
 check('wrong source','SOURCE_UNVERIFIED',sources=set())
 for f,bad,reason in [('record_key',['other'],'RECORD_MISMATCH'),('version_key','other','VERSION_MISMATCH'),('unit','kg','UNIT_MISMATCH'),('aggregation','state_endpoint','AGGREGATION_MISMATCH'),('interval',[0,86400],'INTERVAL_MISMATCH')]:
  r=copy.deepcopy(q);r[f]=bad;check(f,reason,req=r)
 x=copy.deepcopy(e);x['value']=None;check('unknown with no reason','MISSING_REASON',ev=x)
 x['missing_reason']='not measured';check('unknown with reason remains missing','NO_VALUE_DIAGNOSTIC',ev=x)
 check('unknown not supply','MISSING_VALUE',ev=x,req=request(x,'actual_supply'))
 x=copy.deepcopy(e);x['value']=float('nan');check('NaN blocked','FINITE_VALUE',ev=x)
 x=copy.deepcopy(e);x['value']=True;check('boolean not numeric','FINITE_VALUE',ev=x)
 x=copy.deepcopy(e);x['interval']=[3,3];check('empty interval','INTERVAL',ev=x)
 x=copy.deepcopy(e);x['status']='qualified_runtime';check('self-assert qualification lacks branch','WORLD_BINDING_REQUIRED',ev=x,req=request(x,'actual_supply'))
 x['world_binding']={'world':'world:fixture','branch':'branch:fixture','snapshot':'snap:fixture'}
 r=request(x,'actual_supply');r['dependencies']=['finite_rights','capacity','storage_energy','quality']
 check('self-assert qualification lacks external attestation','ATTESTATION_UNRESOLVED',ev=x,req=r)
 att={digest(x):{'uses':['actual_supply'],'required_gates_pass':True,'world_binding':x['world_binding'],'version_key':x['version_key'],'dependencies':['finite_rights','capacity','storage_energy','quality']}}
 check('manufactured all required evidence','AUTHORIZED_IN_TEST_ORACLE',ev=x,req=r,att=att)
 b=copy.deepcopy(att);b[digest(x)]['dependencies'].remove('quality')
 check('missing quality','DEPENDENCY_UNRESOLVED',ev=x,req=r,att=b)
 b=copy.deepcopy(att);b[digest(x)]['required_gates_pass']=False
 check('gates false','CAPABILITY_UNVERIFIED',ev=x,req=r,att=b)
 b=copy.deepcopy(att);b[digest(x)]['world_binding']={'world':'world:other'}
 check('attestation branch/world scope','ATTESTATION_SCOPE',ev=x,req=r,att=b)
 # Candidate fixture admission separate from actual life
 ob=copy.deepcopy(e);ob.update(kind='fixture_width',status='design_candidate',aggregation='fixed_dimension',interval=None,value=1.6,unit='m')
 check('candidate dimensions only','DESIGN_FIXTURE_ONLY',ev=ob,req=request(ob,'representative_design'))
 check('candidate dimensions cannot produce completed life outcome','NOT_QUALIFIED',ev=ob,req=request(ob,'actual_life'))
 check('climate candidate not facility dimension','DESIGN_KIND_MISMATCH',req=request(e,'representative_design'))
 return results
if __name__=='__main__':
 a=tests();(P/'ADMISSION-TESTS.json').write_text(json.dumps(a,indent=2)+'\n')
 summary={'scope':'manufactured independent admission controls; actual attestation registry empty','checks':len(a),'passed':sum(r['passed'] for r in a),'failed':sum(not r['passed'] for r in a),'actual_production_admissions':0}
 (P/'ADMISSION-SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n')
 print(summary);assert all(r['passed'] for r in a)
