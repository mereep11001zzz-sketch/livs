"""Design-only exact reference and evidence gating. Original schemas unchanged.
A test resolver, not runtime authority or full world service."""
from pathlib import Path
from dataclasses import dataclass
import json, hashlib, math, copy, re
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
P=Path(__file__).resolve().parent
BASE=P/'contract-original'/'schemas'
SCHEMAS={p.stem:json.loads(p.read_text()) for p in sorted(BASE.glob('*.json'))}
BY_URN={s['$id']:s for s in SCHEMAS.values()}
REG=Registry().with_resources((s['$id'],Resource.from_contents(s)) for s in SCHEMAS.values())
def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf-8')
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def pointer(doc,frag):
 if not frag:return doc
 assert frag.startswith('/')
 for s in frag[1:].split('/'):doc=doc[s.replace('~1','/').replace('~0','~')]
 return doc
def deref(ref,current):
 urn,_,frag=ref.partition('#'); urn=urn or current
 return pointer(BY_URN[urn],frag),urn

CAT={}
REFS=[]
def walk(x,urn,path=''):
 if isinstance(x,dict):
  if '$ref' in x:
   r=x['$ref'];d,u=deref(r,urn);assert isinstance(d,dict)
   REFS.append((urn,path+'/$ref',r,u))
  for k,v in x.items():walk(v,urn,path+'/'+k)
 elif isinstance(x,list):
  for i,v in enumerate(x):walk(v,urn,path+'/'+str(i))
for name,s in SCHEMAS.items():
 Draft202012Validator.check_schema(s)
 urn=s['$id'];walk(s,urn)
 for branch in s['oneOf']:
  props=branch['properties'];tag=next(k for k,v in props.items() if 'const' in v)
  kind=props[tag]['const'];r=props['record']['$ref'];body,_=deref(r,urn)
  CAT[urn,kind]={'package':name,'contract':urn,'kind':kind,'tag':tag,'definition':r,'required':body.get('required',[]),'has_native_self':'self' in body.get('required',[]),'has_native_context':'context' in body.get('required',[]),'identity_mode':'native_self' if 'self' in body.get('required',[]) else 'explicit_adapter_required'}
assert len(CAT)==134 and sum(e['package']!='world' for e in CAT.values())==116
assert sum(e['has_native_self'] for e in CAT.values())==85
VAL={s['$id']:Draft202012Validator(s,registry=REG) for s in SCHEMAS.values()}
# Minimal artificial shape fixtures; never world settings.
def str_value(pattern,seed):
 if pattern.startswith('^world:'):return 'world:fixture'
 if pattern.startswith('^branch:'):return 'branch:fixture'
 if pattern.startswith('^lineage:'):return 'lineage:fixture'
 if pattern.startswith('^[0-9]+'):return '0.1.0'
 if pattern in ('^(0|[1-9][0-9]*)$','^(0|-?[1-9][0-9]*)$'):return str(seed+1)
 if pattern.startswith('^[a-f0-9]'):return ('a' if seed%2==0 else 'b')*(64 if '{64}' in pattern else 40)
 if 'A-Za-z0-9_' in pattern:return 'fixture:'+str(seed)
 raise ValueError(pattern)
def make(s,urn,seed=0,depth=0):
 if depth>25:raise ValueError('recursion')
 if '$ref' in s:
  d,u=deref(s['$ref'],urn);return make(d,u,seed,depth+1)
 if 'const' in s:return copy.deepcopy(s['const'])
 if 'enum' in s:return copy.deepcopy(s['enum'][seed%len(s['enum'])])
 if 'anyOf' in s:
  opts=sorted(s['anyOf'],key=lambda x:x.get('type')!='null')
  for d in opts:
   try:return make(d,urn,seed,depth+1)
   except ValueError:pass
  raise ValueError('no anyOf')
 typ=s.get('type')
 if typ=='null':return None
 if typ=='object':return {k:make(s['properties'][k],urn,seed+3*i,depth+1) for i,k in enumerate(s.get('required',[]))}
 if typ=='array':
  n=s.get('minItems',0)
  if n==0:return []
  return [make(s['items'],urn,seed+101*i,depth+1) for i in range(n)]
 if typ=='boolean':return bool(seed%2)
 if typ=='string':
  if 'pattern' in s:return str_value(s['pattern'],seed)
  return 'fixture-'+str(seed)
 if typ in ('number','integer'):
  lo=s.get('minimum',s.get('exclusiveMinimum',0))
  if 'exclusiveMinimum' in s:lo=max(lo,s['exclusiveMinimum']+(1 if typ=='integer' else 0.125))
  hi=s.get('maximum',math.inf)
  x=min(hi,max(lo,0))
  return int(math.ceil(x)) if typ=='integer' else float(x)
 raise ValueError((typ,s))
def make_wrapper(c,seed):
 d,u=deref(c['definition'],c['contract']);r=make(d,u,seed)
 # Native exact self and context deliberately share fixed world/branch/shape version.
 if c['has_native_self']:
  r['self']={'context':{'world_id':'world:fixture','branch_id':'branch:fixture','schema_version':'0.1.0'},'id':'record:'+str(seed),'revision':'1'}
  if c['has_native_context']:r['context']=copy.deepcopy(r['self']['context'])
 return {c['tag']:c['kind'],'record':r}

def key(world,branch,contract,id,version,revision):
 return world,branch,contract,id,version,revision
def refkey(ref,world,branch):
 return key(world,branch,ref['contract'],ref['record_id'],ref['version'],ref['revision'])
@dataclass
class Entry:
 wrapper:dict
 data_hash:str
 access:str
 scope:str
 epoch:str
 status:str
 commit_seq:str
 valid_from:int
 valid_until:int
 record_type:str

class Oracle:
 """Read-only design fixture. No live authority, migration or network."""
 def __init__(self):self.records={}
 def insert(self,contract,wrapper,*,scope='fixture-reader',epoch='1',status='synthetic',commit_seq='1',access='allowed',valid_from=0,valid_until=100):
  tags=['kind','record_type'];kind=next((wrapper[t] for t in tags if t in wrapper),None)
  c=CAT.get((contract,kind))
  if not c:return 'TYPE_UNKNOWN'
  if not VAL[contract].is_valid(wrapper):return 'SHAPE'
  if not c['has_native_self']:return 'ADAPTER_REQUIRED'
  r=wrapper['record'];s=r['self'];cx=s['context']
  if c['has_native_context'] and r['context']!=cx:return 'CONTEXT'
  k=key(cx['world_id'],cx['branch_id'],contract,s['id'],cx['schema_version'],s['revision'])
  h=digest(wrapper)
  e=Entry(copy.deepcopy(wrapper),h,access,scope,epoch,status,commit_seq,valid_from,valid_until,kind)
  if k in self.records:return 'DUPLICATE_SAME' if self.records[k]==e else 'DUPLICATE_CONFLICT'
  self.records[k]=e
  return 'INSERTED_SYNTHETIC'
 def resolve(self,ref,*,world,branch,expected_type,scope,epoch,time,expected_hash,allow_status=('synthetic',)):
  try:
   if set(ref)!=set(('contract','record_id','version','revision')):return 'REF_SHAPE'
   con=ref['contract']
   if con not in BY_URN:return 'CONTRACT_UNKNOWN'
   if (con,expected_type) not in CAT:return 'EXPECTED_TYPE_UNKNOWN'
   k=refkey(ref,world,branch);e=self.records.get(k)
   if not e:return 'REFERENCE_UNRESOLVED'
   if e.record_type!=expected_type:return 'TYPE_MISMATCH'
   if e.access!='allowed' or scope!=e.scope:return 'ACCESS_UNRESOLVED' if e.access=='unknown' else 'ACCESS_DENIED'
   if epoch!=e.epoch:return 'AUTHORITY_EPOCH'
   if not e.valid_from<=time<e.valid_until:return 'EFFECTIVE_INTERVAL'
   if e.status not in allow_status:return 'EVIDENCE_STATUS'
   if not expected_hash:return 'HASH_REQUIRED'
   if e.data_hash!=expected_hash:return 'HASH_MISMATCH'
   if digest(e.wrapper)!=e.data_hash:return 'CORRUPT_RECORD'
   return 'RESOLVED_SYNTHETIC'
  except (KeyError,TypeError,ValueError):
   return 'REF_SHAPE'

if __name__=='__main__':
 out=[];fixtures=[];checks=[];oracle=Oracle()
 def check(name,expected,observed,case):
  checks.append(dict(case=case,name=name,expected=expected,observed=observed,passed=expected==observed))
 for i,c in enumerate(CAT.values(),1):
  case=c['package']+'|'+c['kind'];con=c['contract'];w=make_wrapper(c,i)
  errors=list(VAL[con].iter_errors(w))
  if errors:
   check('schema_shape','VALID','INVALID',case)
   out.append({'case':case,'error':str(errors[0])[:1200]});continue
  check('schema_shape','VALID','VALID',case);fixtures.append({'contract':con,'wrapper':w})
  got=oracle.insert(con,w)
  if not c['has_native_self']:
   check('non_self_adapter','ADAPTER_REQUIRED',got,case);continue
  check('register','INSERTED_SYNTHETIC',got,case)
  r=w['record']['self'];ctx=r['context'];ref={'contract':con,'record_id':r['id'],'version':ctx['schema_version'],'revision':r['revision']}
  kw=dict(world=ctx['world_id'],branch=ctx['branch_id'],expected_type=c['kind'],scope='fixture-reader',epoch='1',time=0,expected_hash=digest(w))
  check('exact','RESOLVED_SYNTHETIC',oracle.resolve(ref,**kw),case)
  for field,bad in [('revision','2'),('version','9.9.9'),('record_id','record:absent')]:
   x=copy.deepcopy(ref);x[field]=bad;check('wrong_'+field,'REFERENCE_UNRESOLVED',oracle.resolve(x,**kw),case)
  for field,bad,reason in [('world','world:other','REFERENCE_UNRESOLVED'),('branch','branch:other','REFERENCE_UNRESOLVED'),('scope','other-reader','ACCESS_DENIED'),('epoch','2','AUTHORITY_EPOCH'),('time',100,'EFFECTIVE_INTERVAL'),('expected_hash','0'*64,'HASH_MISMATCH'),('expected_hash',None,'HASH_REQUIRED'),('allow_status',('qualified',),'EVIDENCE_STATUS')]:
   x=kw.copy();x[field]=bad;check('wrong_'+field,reason,oracle.resolve(ref,**x),case)
  other=next(k for k in CAT if k[0]==con and k[1]!=c['kind'])
  x=kw.copy();x['expected_type']=other[1]
  check('wrong_type','TYPE_MISMATCH',oracle.resolve(ref,**x),case)
  check('exact_replay_no_duplicate','DUPLICATE_SAME',oracle.insert(con,w),case)
  check('same_key_different_access','DUPLICATE_CONFLICT',oracle.insert(con,w,access='denied'),case)
  # Corruption within a stored copy, same exact ref, must fail.
  k=refkey(ref,kw['world'],kw['branch']);e=oracle.records[k]
  prior=e.wrapper;e.wrapper={'invalid':'changed'}
  check('tampered_record','CORRUPT_RECORD',oracle.resolve(ref,**kw),case);e.wrapper=prior
  # Additional branch mismatch in native context when a separate context field is present.
  if c['has_native_context']:
   bad=copy.deepcopy(w);bad['record']['context']['branch_id']='branch:other'
   check('context_self_disagreement','CONTEXT',oracle.insert(con,bad),case)
 # Persist deterministic fixtures and result trace.
 for path,value in [('TYPE-CATALOG.json',list(CAT.values())),('SCHEMA-REFS.json',[dict(contract=x[0],path=x[1],ref=x[2],resolved_urn=x[3]) for x in REFS]),('SYNTHETIC-FIXTURES.json',fixtures),('RESOLVER-TESTS.json',checks),('RESOLVER-ERRORS.json',out)]:
  (P/path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
 summary={'scope':'design-only synthetic exact resolution, no production authorization','schemas':len(SCHEMAS),'supplement_types':sum(c['package']!='world' for c in CAT.values()),'world101_types':sum(c['package']=='world' for c in CAT.values()),'schema_refs':len(REFS),'native_self_types':sum(c['has_native_self'] for c in CAT.values()),'adapter_required_types':sum(not c['has_native_self'] for c in CAT.values()),'valid_fixtures':len(fixtures),'stored_synthetic_records':len(oracle.records),'checks':len(checks),'passed':sum(c['passed'] for c in checks),'failed':sum(not c['passed'] for c in checks),'invalid_shapes':len(out),'product_tests':0}
 (P/'RESOLVER-SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n')
 print(summary)
 for o in out:print(o['case'],o['error'][:240])
 assert not out and all(c['passed'] for c in checks)
