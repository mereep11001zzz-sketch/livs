"""R03 test-only integration oracle using exact R02 plans. Not runtime or product authority."""
from pathlib import Path
import hashlib,json,copy
P=Path(__file__).resolve().parent; prior=P.parents[1]/'parallel-r02'
J=lambda p:json.loads(p.read_text())
H=lambda v:hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest()
sources=['root/TIME-PLAN-BUDGETS.json','representative/r01-input.json','root/COUPLING-BOUNDARY.json','root/time-standard.json','root/R02-CROSS-TRACK-JOIN.json']
manifest={r['path']:r for r in J(prior/'PUBLICATION-MANIFEST.json')['files']}
for n in sources:assert hashlib.sha256((prior/n).read_bytes()).hexdigest()==manifest[n]['sha256']
plans={r['actor']:r for r in J(prior/sources[0]) if r['plan_id'] in ['W131-PLAN-01','W131-PLAN-03','W131-PLAN-05']}
seats={v['variant_id']:{r['reference_actor']:r['entity_id'] for r in v['seats']} for v in J(prior/sources[1])['variants']}
assert len(plans)==3 and len(seats)==2
S=23400000000;E=24300000000;assert {(a['scheduled_start_world_us'],a['scheduled_end_world_us'],a['quantized_budget_us']) for a in plans.values()}=={(S,E,115625000)}
# Fixed abstract test evidence; no R03 body/supply result is authority. Candidate and synthetic modes separate.
class Episode:
 def __init__(self,layout,mode='candidate'):
  self.layout=layout;self.mode=mode;self.world='fixture:W131';self.branch='fixture:isolated';self.rev=0;self.stock=3;self.holds={};self.state={};self.receipts={};self.journal=[]
  self.assert_invariants()
 def snapshot(self):return copy.deepcopy(self.__dict__)
 @classmethod
 def reopen(cls,d):
  x=cls(d['layout'],d['mode']);x.__dict__=copy.deepcopy(d);x.assert_invariants();return x
 def assert_invariants(self):
  assert 0<=self.stock<=3 and len(set(self.holds.values()))==len(self.holds)
  assert self.stock+sum(s=='COMPLETED' for s in self.state.values())==3
  assert all(a in plans and self.holds[a]==seats[self.layout][a] and self.state[a]=='RESERVED' for a in self.holds)
  assert self.rev==len(self.journal)
 def command(self,k):
  h=H(k);cid=k['id'];old=self.receipts.get(cid)
  if old:return old['code'] if h==old['hash'] else 'COMMAND_ID_CONFLICT'
  a=k['actor'];act=k['action'];t=k['world_us'];code='INVALID'
  if k['world']!=self.world or k['branch']!=self.branch:code='SCOPE_MISMATCH'
  elif k['layout']!=self.layout or k['seat']!=seats[self.layout].get(a):code='SEAT_IDENTITY_MISMATCH'
  elif k['expected_rev']!=self.rev:code='STALE_REVISION'
  elif not (S<=t<=E):code='OUTSIDE_WINDOW'
  elif act=='reserve':
   if t==E:code='OUTSIDE_WINDOW'
   elif a in self.state:code='ACTOR_ALREADY_STARTED'
   else:self.holds[a]=k['seat'];self.state[a]='RESERVED';code='RESERVED'
  elif self.state.get(a)!='RESERVED':code='NO_RESERVATION'
  elif act=='cancel':self.holds.pop(a);self.state[a]='CANCELLED';code='CANCELLED'
  elif act=='complete':
   # Both references must be independently issued in the same synthetic fixture.
   expected={'scope':'fixture-only','actor':a,'seat':k['seat'],'layout':self.layout,'body':'fixture:performed','food':'fixture:stock-issued','source_climate':'not-required-for-stock-fixture','actual_product':False}
   if self.mode!='synthetic':code='CANDIDATE_NOT_EXECUTION'
   elif k.get('evidence')!=expected:code='EVIDENCE_UNRESOLVED'
   elif type(k.get('elapsed_real_us')) is not int or not (0<k['elapsed_real_us']<=115625000):code='TIME_BUDGET_INVALID'
   elif self.stock<=0:code='STOCK_UNAVAILABLE'
   else:self.stock-=1;self.holds.pop(a);self.state[a]='COMPLETED';code='COMPLETED_FIXTURE'
  if code in ['RESERVED','CANCELLED','COMPLETED_FIXTURE']:
   self.rev+=1;self.journal.append({'seq':self.rev,'code':code,'command_hash':h,'actor':a})
  self.receipts[cid]={'hash':h,'code':code};self.assert_invariants();return code
tests=[]
def ck(n,a,b):tests.append({'name':n,'expected':b,'observed':a,'pass':a==b});assert a==b,n
for layout in seats:
 other=next(l for l in seats if l!=layout)
 for mode in ['candidate','synthetic']:
  for order in [list(plans),list(reversed(plans))]:
   x=Episode(layout,mode)
   def cmd(a,action,i,t=S,**kw):
    ev={'scope':'fixture-only','actor':a,'seat':seats[layout][a],'layout':layout,'body':'fixture:performed','food':'fixture:stock-issued','source_climate':'not-required-for-stock-fixture','actual_product':False}
    return dict(id=f'{i}:{a}',actor=a,action=action,layout=layout,seat=seats[layout][a],world=x.world,branch=x.branch,expected_rev=x.rev,world_us=t,evidence=ev,elapsed_real_us=115625000)|kw
   for a in order:
    ck('early reject',x.command(cmd(a,'reserve','early',S-1)),'OUTSIDE_WINDOW')
    ck('wrong alternative',x.command(cmd(a,'reserve','alt',layout=other,seat=seats[other][a])),'SEAT_IDENTITY_MISMATCH')
    k=cmd(a,'reserve','r')
    ck('reserve',x.command(k),'RESERVED');old=x.snapshot()
    ck('retry same',x.command(k),'RESERVED');ck('retry unchanged snapshot',x.snapshot(),old)
    ck('changed payload same ID',x.command(k|{'world_us':S+1}),'COMMAND_ID_CONFLICT')
   ck('all held',len(x.holds),3);ck('no stock consumed',x.stock,3)
   x=Episode.reopen(x.snapshot());ck('restored 3 held',len(x.holds),3)
   a,b,c=order
   ck('cross branch',x.command(cmd(a,'complete','branch',branch='other')),'SCOPE_MISMATCH')
   ck('stale',x.command(cmd(a,'complete','stale',expected_rev=x.rev-1)),'STALE_REVISION')
   ck('late',x.command(cmd(a,'complete','late',E+1)),'OUTSIDE_WINDOW')
   if mode=='synthetic':
    ck('candidate evidence',x.command(cmd(a,'complete','bad',evidence={'scope':'candidate'})),'EVIDENCE_UNRESOLVED')
    ck('budget over',x.command(cmd(a,'complete','over',elapsed_real_us=115625001)),'TIME_BUDGET_INVALID')
   k=cmd(a,'complete','complete',E)
   exp='COMPLETED_FIXTURE' if mode=='synthetic' else 'CANDIDATE_NOT_EXECUTION'
   ck('completion at end',x.command(k),exp);q=x.snapshot();ck('retry completion',x.command(k),exp);ck('no double consume',x.snapshot(),q)
   ck('cancel',x.command(cmd(b,'cancel','cancel',E)),'CANCELLED')
   ck('cancelled cannot complete',x.command(cmd(b,'complete','non',E)),'NO_RESERVATION')
   ck('remaining stock',x.stock,2 if mode=='synthetic' else 3)
   ck('terminal no reacquire',x.command(cmd(b,'reserve','terminal',E)),'OUTSIDE_WINDOW')
   ck('actual product not claimed',x.mode=='production',False)
   x.assert_invariants()
out={'scope':'fixture-only transaction boundary; no action or supply performed','prior_sources':{n:manifest[n]['sha256'] for n in sources},'tests':tests,'passed':len(tests),'failed':0,'actual_body_actions':0,'actual_supply':0,'production_authorization':False}
(P/'EPISODE-GATE.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('episode gate',len(tests),'PASS')
