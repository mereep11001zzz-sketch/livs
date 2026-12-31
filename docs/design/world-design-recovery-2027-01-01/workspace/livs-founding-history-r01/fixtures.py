# Pure synthetic contract fixtures, no game engine and no canonical timeline mutating.
# Explicit reference or authority must establish effects, not country labels or time proximity.
import json,copy,csv
from pathlib import Path
p=Path(__file__).resolve().parent
results=[]
def test(group,case,actual,expected):
 results.append(dict(group=group,case=case,actual=json.dumps(actual,ensure_ascii=False,sort_keys=True),expected=json.dumps(expected,ensure_ascii=False,sort_keys=True),passed=actual==expected))
def occurrence(a,b,corroboration=False,same_claim_identity=False):
 # Corroboration here is an explicit supplied record linking identities, not inferred by date/location.
 overlap=max(a['lo'],b['lo'])<min(a['hi'],b['hi'])
 compatible=overlap and bool(set(a['participants'])&set(b['participants']))
 if same_claim_identity and not compatible:return {'status':'disputed_candidate','claims':2,'events_asserted':0,'rights':False}
 if corroboration and compatible:return {'status':'shared_candidate','claims':2,'events_asserted':1,'rights':False}
 return {'status':'separate_candidates','claims':2,'events_asserted':0,'rights':False}
a={'lo':(761-2301)*365,'hi':(762-2301)*365,'participants':['synthetic-A','synthetic-B'],'place':'synthetic island'}
b=copy.deepcopy(a)
test('event','same window/island but no corroboration',occurrence(a,b),{'status':'separate_candidates','claims':2,'events_asserted':0,'rights':False})
test('event','corroboration and compatible claims',occurrence(a,b,True),{'status':'shared_candidate','claims':2,'events_asserted':1,'rights':False})
b['participants']=['synthetic-C']
test('event','identified same claim but incompatible participants',occurrence(a,b,True,True),{'status':'disputed_candidate','claims':2,'events_asserted':0,'rights':False})
test('event','incompatible separate claims',occurrence(a,b,True),{'status':'separate_candidates','claims':2,'events_asserted':0,'rights':False})
b=copy.deepcopy(a);b['lo']=a['hi'];b['hi']=b['lo']+365
test('event','half-open disjoint windows',occurrence(a,b,True,True),{'status':'disputed_candidate','claims':2,'events_asserted':0,'rights':False})
# A year-only timestamp doesn't give a precise day or causality. Explicit ordering distinct from dates.
def precedence(a,b,asserted=False):
 if a['hi']<=b['lo']:return 'strict_before'
 if a['lo']>=b['hi']:return 'contradiction' if asserted else 'strict_after'
 return 'asserted_order_within_window' if asserted else 'unresolved'
b=copy.deepcopy(a)
test('ordering','equal year no order',precedence(a,b),'unresolved')
test('ordering','explicit before within same year',precedence(a,b,True),'asserted_order_within_window')
b['lo']=a['lo']-365;b['hi']=a['lo']
test('ordering','asserted order impossible',precedence(a,b,True),'contradiction')
def acyclic(edges):
 graph={}
 for n,m,kind in edges:
  if kind=='causal':graph.setdefault(n,set()).add(m)
 def visit(n,active,done):
  if n in active:return False
  if n in done:return True
  if not all(visit(m,active|{n},done) for m in graph.get(n,set())):return False
  done.add(n);return True
 done=set()
 return all(visit(n,set(),done) for n in graph)
test('ordering','mutual trade not causal cycle',acyclic([('A','B','trade'),('B','A','trade')]),True)
test('ordering','causal cycle rejected',acyclic([('A','B','causal'),('B','A','causal')]),False)
# Versioned jurisdiction, physically same house/workshop, stable identity.
T=1000
versions=[{'lo':0,'hi':T,'jurisdiction':'synthetic-old'},{'lo':T,'hi':9999,'jurisdiction':'synthetic-new'}]
base={'person_id':'synthetic-L1','home_cell':52,'works_at':'synthetic-shop','property_owner':'synthetic-L1','birth_cell':52,'birth_tick':100,'birth_jurisdiction':'synthetic-old','citizenship':'synthetic-old','family':['synthetic-L2'],'property_id':'synthetic-prop'}
def query(t,explicit_rule=None,eligible=None):
 v=[x['jurisdiction'] for x in versions if x['lo']<=t<x['hi']]
 if len(v)!=1:return {'error':'missing_or_overlapping_jurisdiction'}
 x=copy.deepcopy(base);x['current_jurisdiction']=v[0];x['present_country_label']='synthetic-new'
 # nationality or title not inferred by jurisdiction, only effect with evidence and effective time
 if explicit_rule=='citizenship_transition' and t>=T and eligible is True:x['citizenship']='synthetic-new'
 return x
for t,j in [(T-1,'synthetic-old'),(T,'synthetic-new'),(T+1,'synthetic-new')]:
 ex=dict(base,current_jurisdiction=j,present_country_label='synthetic-new');test('jurisdiction',str(t),query(t),ex)
test('jurisdiction','explicit and eligible transition',query(T,'citizenship_transition',True)['citizenship'],'synthetic-new')
test('jurisdiction','conditional rule without eligibility',query(T,'citizenship_transition',None)['citizenship'],'synthetic-old')
test('jurisdiction','rule before effective date',query(T-1,'citizenship_transition',True)['citizenship'],'synthetic-old')
test('jurisdiction','outside interval does not label',query(9999),{'error':'missing_or_overlapping_jurisdiction'})
# Treaty instruments require identified signatories, ratification, scope, effective time; exchange evidence alone does not grant rights.
def treaty(instrument,t,scope):
 return bool(instrument and set(instrument['ratified'])==set(instrument['parties']) and instrument['signed'] and instrument['effective']<=t<instrument['expires'] and scope in instrument['scope'])
ins={'signed':True,'parties':['A','B'],'ratified':['A','B'],'effective':T,'expires':T+100,'scope':['inspection']}
test('treaty','shared event without instrument',treaty(None,T,'inspection'),False)
test('treaty','before effective',treaty(ins,T-1,'inspection'),False)
test('treaty','effective exact boundary',treaty(ins,T,'inspection'),True)
test('treaty','other right never implied',treaty(ins,T,'crossing'),False)
test('treaty','one party has not ratified',treaty(dict(ins,ratified=['A']),T,'inspection'),False)
test('treaty','expiry exact boundary',treaty(ins,T+100,'inspection'),False)
# Founding and constitutional reform distinctly model identity.
def change(old_id,kind,successor=None,authority=False):
 if not authority:return {'outcome':'unconfirmed','current':old_id}
 if kind=='reform':return {'outcome':'new_version','current':old_id}
 if kind=='foundation' and successor and successor!=old_id:return {'outcome':'successor','current':successor}
 return {'outcome':'invalid','current':old_id}
test('state','reform',change('A','reform',authority=True),{'outcome':'new_version','current':'A'})
test('state','foundation',change('A','foundation','B',True),{'outcome':'successor','current':'B'})
test('state','ambiguous proposal',change('A','foundation','B',False),{'outcome':'unconfirmed','current':'A'})
test('state','foundation cannot silently reuse predecessor',change('A','foundation','A',True),{'outcome':'invalid','current':'A'})
with (p/'synthetic-matched-fixtures.tsv').open('w',encoding='utf-8',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(results[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(results)
report={'synthetic_contract_cases':len(results),'passed':sum(x['passed'] for x in results),'real_country_event_verified':0,'actual_game_executed':False}
(p/'fixture-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(report);assert all(x['passed'] for x in results)
