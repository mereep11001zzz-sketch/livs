"""Design-only closed fixture. W100 is unchanged. Integers here are test values,
not the production serialization choice (W100 uses decimal-string counters)."""
import copy, json, hashlib, math
from pathlib import Path
from jsonschema import Draft202012Validator
P=Path(__file__).resolve().parent
SCHEMA=json.loads((P/'integration-probe.schema.json').read_text())
Draft202012Validator.check_schema(SCHEMA)
v=Draft202012Validator(SCHEMA)
def need(cond, reason):
 if not cond: raise ValueError(reason)
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def source(key):
 return dict(commit='e55d3f06fa900557832c38ad6b18a3dc0f57f37a',path='WORLD130 synthetic fixture (not repository population data)',key=key,version='fixture-1')
def entity(id,kind,location=None,owner=None,body=None,balance=0):
 return dict(id=id,kind=kind,authority_region='region:r1',epoch=0,revision=0,payload_ref='fixture:'+id,lod='near',location_id=location,owner_id=owner,design_key=None,balance_minor=balance,body_revision=body,derived_body_revision=body,mass_kg=0)
def initial():
 return dict(world_id='world:fixture',branch_id='branch:main',schema_version='1.0.0',bundle_sha256='a'*64,rule_sha256='b'*64,world_time_us='0',world_min=0,tick_id=0,commit_seq=0,action_seconds=0,bio_time_us='0',
 regions=[dict(region_id='region:r1',country_key='candidate:1',frame_version='fixture-1',terrain_version='fixture-terrain',water_version='fixture-water',climate_version='fixture-climate',social_version='fixture-social'),dict(region_id='region:r2',country_key='candidate:2',frame_version='fixture-1',terrain_version='fixture-terrain',water_version='fixture-water',climate_version='fixture-climate',social_version=None)],
 entities=[entity('place:p1','place'),entity('liv:a','liv','place:p1',body=1,balance=100),entity('liv:b','liv','place:p1',body=2,balance=100),entity('obj:o1','obj','place:p1','liv:a'),entity('obj:o2','obj','place:p1','liv:a'),entity('org:shop','org','place:p1')],
 projection=dict(catalog_version='fixture-177-interface-1',scope='synthetic',period='fixture-epoch',target_population=10,target_urban=7,target_rural=3,unallocated_population=4,unallocated_urban=3,unallocated_rural=1,countries=[dict(country_key='candidate:1',territory=source('1'),population_source=source('1'),population=6,urban=4,rural=2,status='candidate',unknown_reason=None),dict(country_key='candidate:2',territory=source('2'),population_source=None,population=None,urban=None,rural=None,status='unknown',unknown_reason='No demographic crosswalk')]),
 cohorts=[dict(cohort_id='cohort:c1',region_id='region:r1',total=6,materialized_ids=['liv:a','liv:b'],abstract_count=4,source=source('1'))],
 claims=[],access=[dict(actor_id='liv:a',place_id='place:p1',physical_connected=True,legal_permission=False,opened=True,fact_id='fact:f1',observed=False,visible_ui=True,liv_knows=False)])
def validate(st):
 v.validate(st)
 es=st['entities']; E={e['id']:e for e in es}; need(len(es)==len(E),'duplicate-live-id')
 R={r['region_id']:r for r in st['regions']}; need(len(R)==len(st['regions']),'duplicate-region')
 P=st['projection']; C={r['country_key']:r for r in P['countries']};need(len(C)==len(P['countries']),'duplicate-country-key')
 if P['scope']=='world-design':
  need(False,'world-design requires pinned catalog_adapter.py; synthetic probe has no authority')
 need(P['target_population']==P['target_urban']+P['target_rural'],'target-balance')
 for c in C.values():
  values=[c[k] for k in ('population','urban','rural')]
  if c['status']=='unknown':need(all(x is None for x in values) and bool(c['unknown_reason']),'unknown-not-zero')
  else:
   need(all(x is not None for x in values) and c['population_source'] is not None and c['unknown_reason'] is None,'missing-population-source')
   need(values[0]==values[1]+values[2],'national-balance')
 for k in ('population','urban','rural'):
  need(sum(c[k] or 0 for c in C.values())+P['unallocated_'+k]==P['target_'+k],'global-'+k+'-balance')
 need(P['unallocated_population']==P['unallocated_urban']+P['unallocated_rural'],'unallocated-balance')
 for r in R.values():need(r['country_key'] in C,'region-country-dangling')
 for e in es:
  need(e['authority_region'] in R,'unknown-authority-region')
  need(e['id'].startswith(e['kind']+':'),'wrong-live-prefix')
  need(e['location_id'] is None or e['location_id'] in E and E[e['location_id']]['kind']=='place','invalid-location')
  need(e['owner_id'] is None or e['owner_id'] in E,'dangling-owner')
  if e['kind']=='liv': need(e['body_revision'] is not None and e['body_revision']==e['derived_body_revision'],'stale-body-derived')
  else:need(e['body_revision'] is None and e['derived_body_revision'] is None,'nonliv-body')
 seen=set(); ids=set()
 for c in st['cohorts']:
  need(c['cohort_id'] not in ids,'duplicate-cohort');ids.add(c['cohort_id'])
  need(c['region_id'] in R,'missing-cohort-region')
  need(c['total']==len(c['materialized_ids'])+c['abstract_count'],'cohort-double-count')
  for i in c['materialized_ids']:
   need(i not in seen and i in E and E[i]['kind']=='liv' and E[i]['authority_region']==c['region_id'],'materialized-id-duplicate-or-region');seen.add(i)
 for r in st['claims']:
  need(r['actor_id'] in E and r['resource_id'] in E and int(r['start_us'])<int(r['end_us']),'invalid-claim')
 # Exclusive fixture resources, actor itself cannot overlap activities.
 for i,a in enumerate(st['claims']):
  for b in st['claims'][i+1:]:
   if a['actor_id']==b['actor_id'] or a['resource_id']==b['resource_id']:
    need(not(int(a['start_us'])<int(b['end_us']) and int(b['start_us'])<int(a['end_us'])),'claim-overlap')
 for a in st['access']:
  need(a['actor_id'] in E and a['place_id'] in E,'unknown-access-ref')
  need(not(a['liv_knows'] and not a['observed']),'knowledge-leak') # no alternative communication in this fixture
 need(int(st['world_time_us'])//60000000==st['world_min'],'clock-inconsistent')
 return E
class Journal:
 def __init__(self, st): self.state=copy.deepcopy(st);validate(self.state);self.events=[];self.receipts={}
 def apply(self,c):
  v.validate(c); key=c['id']; sha=digest(c)
  need(all(c[k]==self.state[k] for k in ('world_id','branch_id','schema_version','bundle_sha256')),'world-branch-or-bundle-mismatch')
  if key in self.receipts:
   need(self.receipts[key]['payload_hash']==sha,'command-id-reused');return copy.deepcopy(self.receipts[key])
  st=copy.deepcopy(self.state); E=validate(st); a=E[c['actor_id']]
  need(all(c[k]==st[k] for k in ('world_id','branch_id','schema_version','bundle_sha256')),'world-branch-or-bundle-mismatch')
  if c['object_id'] in E: need(E[c['object_id']]['revision']==c['expected_object_revision'],'stale-object-revision')
  need(a['authority_region']==c['region'] and a['epoch']==c['epoch'],'authority-fence')
  need(a['revision']==c['expected_revision'],'stale-revision')
  need(int(c['submitted_us'])<=int(st['world_time_us']),'future-command')
  t=c['type']; o=c['object_id']; d=c['destination']; n=c['value']; before=sum(e['balance_minor'] for e in st['entities'])
  if t=='transfer-ownership':
   ob=E[o]; buyer=E[d]; need(ob['owner_id']==a['id'],'not-owner');need(buyer['balance_minor']>=n,'insufficient-funds')
   buyer['balance_minor']-=n;a['balance_minor']+=n;ob['owner_id']=d;ob['revision']+=1;buyer['revision']+=1
  elif t=='region-transfer':
   need(d!=a['authority_region'] and any(r['region_id']==d for r in st['regions']),'bad-region')
   for co in st['cohorts']:
    if a['id'] in co['materialized_ids']:
     co['materialized_ids'].remove(a['id']);co['total']-=1
     dest=next((k for k in st['cohorts'] if k['region_id']==d),None)
     if not dest:dest=dict(cohort_id='cohort:dest-'+d,region_id=d,total=0,materialized_ids=[],abstract_count=0,source=co['source']);st['cohorts'].append(dest)
     dest['total']+=1;dest['materialized_ids'].append(a['id']);break
   a['authority_region']=d;a['epoch']+=1
  elif t=='materialize':
   co=next(x for x in st['cohorts'] if x['cohort_id']==o);need(co['abstract_count']>0,'empty-cohort');need(d not in E,'duplicate-live-id')
   e=entity(d,'liv','place:p1',body=1);e['authority_region']=co['region_id'];st['entities'].append(e);co['abstract_count']-=1;co['materialized_ids'].append(d)
  elif t=='reserve':
   start=int(st['world_time_us']); st['claims'].append(dict(actor_id=a['id'],resource_id=o,start_us=str(start),end_us=str(start+n),quantity=1))
  elif t=='rest': st['action_seconds']+=n # no global timeskip in shared world
  elif t=='control': a['payload_ref']='fixture:controlled:'+a['id'] # same ID
  a['revision']+=1; st['commit_seq']+=1
  validate(st);need(sum(e['balance_minor'] for e in st['entities'])==before,'money-conservation')
  receipt=dict(command_id=key,payload_hash=sha,commit_seq=st['commit_seq'],state_hash=digest(st))
  self.state=st;self.events.append((copy.deepcopy(c),copy.deepcopy(receipt)));self.receipts[key]=receipt;return copy.deepcopy(receipt)
 def restore(self,snapshot,events):
  need(digest(snapshot['state'])==snapshot['hash'],'corrupt-snapshot')
  j=Journal(snapshot['state'])
  for c,r in events:need(j.apply(c)==r,'replay-drift')
  return j
def cmd(j,id,t,o,d,n=0,who='liv:a'):
 a=validate(j.state)[who];return dict(id=id,world_id=j.state['world_id'],branch_id=j.state['branch_id'],schema_version=j.state['schema_version'],bundle_sha256=j.state['bundle_sha256'],expected_object_revision=validate(j.state).get(o,{}).get('revision'),actor_id=who,region=a['authority_region'],epoch=a['epoch'],expected_revision=a['revision'],type=t,object_id=o,destination=d,value=n,submitted_us=j.state['world_time_us'])
def negate(name, fn, expected, results):
 try:fn()
 except Exception as e:
  need(expected in str(e),name+' wrong failure: '+str(e));results.append(dict(test=name,result='pass',expected=expected,observed=str(e)))
 else:raise AssertionError(name+' unexpectedly succeeded')
def test():
 results=[]
 def ok(name,cond):need(cond,name);results.append(dict(test=name,result='pass'))
 st=initial();validate(st);ok('P01 baseline and unknown reserve',True)
 def invalid(field,change): c=copy.deepcopy(st);change(c);validate(c)
 negatives=[
 ('P01 zero substituted for unknown',lambda c:c['projection']['countries'][1].update(population=0),'unknown-not-zero'),
 ('P01 global overcount',lambda c:c['projection'].update(unallocated_population=5),'global-population-balance'),
 ('P01 duplicate country',lambda c:c['projection']['countries'].append(c['projection']['countries'][0]),'duplicate-country-key'),
 ('P01 unknown country mapping',lambda c:c['regions'][0].update(country_key='missing'),'region-country-dangling'),
 ('P02 172/177 projection scope mismatch',lambda c:c['projection'].update(scope='world-design'),'world-design requires pinned catalog_adapter.py'),
 ('P03 duplicate identity',lambda c:c['entities'].append(c['entities'][0]),'duplicate-live-id'),
 ('P03 stale body shape',lambda c:c['entities'][1].update(derived_body_revision=0),'stale-body-derived'),
 ('P03 double-count cohort',lambda c:c['cohorts'][0].update(abstract_count=5),'cohort-double-count'),
 ('P04 dangling owner',lambda c:c['entities'][3].update(owner_id='liv:fake'),'dangling-owner'),
 ('P06 UI not knowledge',lambda c:c['access'][0].update(liv_knows=True),'knowledge-leak'),
 ('P07 wrong clock conversion',lambda c:c.update(world_min=1),'clock-inconsistent')]
 for name,change,err in negatives:negate(name,lambda change=change:invalid(name,change),err,results)
 j=Journal(st);snap={'state':copy.deepcopy(st),'hash':digest(st)}
 c=cmd(j,'cmd:buy','transfer-ownership','obj:o1','liv:b',60)
 r=j.apply(c);ok('P04 transfer and balanced currency',validate(j.state)['obj:o1']['owner_id']=='liv:b' and sum(e['balance_minor'] for e in j.state['entities'])==200)
 ok('P05 idempotent resend',j.apply(c)==r and j.state['commit_seq']==1)
 corrupt=copy.deepcopy(c);corrupt['value']=10
 negate('P05 different payload reuse',lambda:j.apply(corrupt),'command-id-reused',results)
 prior=digest(j.state)
 stale=cmd(j,'cmd:stale-object','transfer-ownership','obj:o2','liv:b',1);stale['expected_object_revision']=99
 negate('P04 stale object revision',lambda:j.apply(stale),'stale-object-revision',results)
 wrong=cmd(j,'cmd:old-bundle','transfer-ownership','obj:o2','liv:b',1);wrong['bundle_sha256']='c'*64
 negate('P02 bundle version mismatch',lambda:j.apply(wrong),'world-branch-or-bundle-mismatch',results)
 negate('P04 duplicate sale',lambda:j.apply(cmd(j,'cmd:again','transfer-ownership','obj:o1','liv:b',1)),'not-owner',results)
 negate('P04 double spend',lambda:j.apply(cmd(j,'cmd:overspend','transfer-ownership','obj:o2','liv:b',100)),'insufficient-funds',results)
 ok('P04 failed transaction no partial visibility',digest(j.state)==prior)
 j.apply(cmd(j,'cmd:materialize','materialize','cohort:c1','liv:c'))
 ok('P03 materialization retains total',j.state['cohorts'][0]['total']==6 and j.state['cohorts'][0]['abstract_count']==3)
 negate('P03 duplicate materialize',lambda:j.apply(cmd(j,'cmd:dup','materialize','cohort:c1','liv:c')),'duplicate-live-id',results)
 j.apply(cmd(j,'cmd:reserve','reserve','obj:o2','',10) | {'destination':'fixture:unused'})
 negate('P05 double-book resource',lambda:j.apply(cmd(j,'cmd:conflict','reserve','obj:o2','fixture:unused',10,'liv:b')),'claim-overlap',results)
 old=cmd(j,'cmd:stale','control','fixture:none','fixture:unused')
 j.apply(cmd(j,'cmd:move','region-transfer','liv:a','region:r2'))
 negate('P05 stale region authority',lambda:j.apply(old),'authority-fence',results)
 ok('P05 transfer preserved individual and cohort partition',validate(j.state)['liv:a']['epoch']==1 and sum(c['total'] for c in j.state['cohorts'])==6)
 t=j.state['world_time_us'];j.apply(cmd(j,'cmd:rest','rest','liv:a','fixture:unused',60))
 ok('P07 personal rest not world time skip',j.state['world_time_us']==t and j.state['action_seconds']==60)
 restored=j.restore(snap,j.events)
 ok('P08 exact replay snapshot and receipts',digest(restored.state)==digest(j.state) and restored.receipts==j.receipts)
 bad=copy.deepcopy(snap);bad['state']['world_min']=17
 negate('P08 corrupt save rejected',lambda:j.restore(bad,j.events),'corrupt-snapshot',results)
 fork=copy.deepcopy(j.state);fork['branch_id']='branch:alternate'
 k=Journal(fork);k.apply(cmd(k,'cmd:fork','control','liv:b','fixture:unused',who='liv:b'))
 negate('P08 other-branch command rejected',lambda:k.apply(cmd(j,'cmd:cross','control','liv:b','fixture:unused',who='liv:b')),'world-branch-or-bundle-mismatch',results)
 ok('P08 isolated branch preserves prior world',j.state['branch_id']=='branch:main' and k.state['branch_id']=='branch:alternate' and k.state['commit_seq']==j.state['commit_seq']+1)
 # W01 fixture independent coordinate/time checks, not native render.
 x,y,z=.2,.3,.4; gltf=(-x,z,y);ok('P02 glTF once',gltf==(-.2,.4,.3) and 1000*.001==1)
 da=math.radians(.2)*1250000
 ok('P02 periodic longitude',abs(da-4363.32313)<.001)
 ok('P06 physical and legal distinct',j.state['access'][0]['physical_connected'] and not j.state['access'][0]['legal_permission'])
 out=dict(tests=len(results),passed=sum(r['result']=='pass' for r in results),results=results,scope='synthetic, not game/177 country execution',initial_hash=digest(st),final_hash=digest(j.state),initial=st,final=j.state,journal=j.events)
 (P/'probe-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
 print(out['passed'],'/',out['tests'])
if __name__=='__main__':test()
