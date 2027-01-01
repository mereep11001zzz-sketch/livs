"""R04 candidate input gate. Fixed R03 diagnostics remain unqualified. Synthetic positive only."""
import json,csv,hashlib,copy,calendar,math
from pathlib import Path
from decimal import Decimal
P=Path(__file__).resolve().parent;R=P.parents[1]/'parallel-r03'
J=lambda p:json.loads(p.read_text()); H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifest={x['path']:x for x in J(R/'PUBLICATION-MANIFEST.json')['files']}
paths=['supply/diagnostic-handoff.tsv','supply/candidate-screen.tsv','climate/TRACK-SUMMARY.json','representative/TRACK-SUMMARY.json','root/EPISODE-GATE.json']
for p in paths:assert manifest[p]['sha256']==H(R/p)
rows=list(csv.DictReader((R/paths[0]).open(),delimiter='\t'))
# Fixed unit conversions, world seconds only. Fictional water budget fixture, no real source qualification.
def k(r):return (r['country_id'],r['hub_id'],r['intake_cell'],r['month'])
assert len(rows)==132==len(set(k(r) for r in rows))
def validate_row(r):
 try:
  m=int(r['month']);days=calendar.monthrange(2301,m)[1];start=sum(calendar.monthrange(2301,n)[1] for n in range(1,m))*86400
  if r['unit']!='m3/world_month':return 'UNIT_MISMATCH'
  if (int(r['start']),int(r['end']))!=(start,start+days*86400):return 'WINDOW_MISMATCH'
  v=Decimal(r['runoff_upstream_m3'])
  if not v.is_finite() or v<0:return 'NONFINITE_OR_NEGATIVE'
  rate=Decimal(r['mean_m3_per_world_second'])
  if not rate.is_finite() or abs(rate*days*86400-v)>Decimal('0.0000005')*days*86400+Decimal('.0005'):return 'RATE_MISMATCH'
  return 'DIAGNOSTIC_VALID'
 except (KeyError,ValueError,ArithmeticError):return 'MALFORMED'
# Fixture independently minted source, permit, storage/withdrawal transaction bind exact IDs and receipt.
fixture={'source_id':'test:isolated-water','world':'fixture:test','branch':'fixture:isolated','country':'test-country','hub':'test-hub','grid':'test-grid','cell':'4','month':1,'unit':'m3/world_month','available_m3':'100','minimum_environment_m3':'30','intake_capacity_m3':'60','treatment_capacity_m3':'40','permit_capacity_m3':'35','asset_revision':1,'qualification':'synthetic-only','actual_supply':False}
class Gate:
 def __init__(self):
  self.f=copy.deepcopy(fixture);self.remaining=Decimal('35');self.seq=0;self.receipts={};self.logs=[]
 def take(self,q):
  # For real/candidate inputs, never credit on qualified-sounding label. Require pin and exact issued source.
  if q.get('source_id')!=self.f['source_id']:return 'SOURCE_NOT_ISSUED'
  for n in ['world','branch','country','hub','grid','cell','month','unit','asset_revision','qualification']:
   if q.get(n)!=self.f[n]:return 'SOURCE_SCOPE_MISMATCH'
  if q.get('actual_supply') is not False:return 'PRODUCTION_UNAUTHORIZED'
  cid=q.get('command_id')
  if not isinstance(cid,str) or not cid:return 'INVALID_COMMAND'
  sig=hashlib.sha256(json.dumps(q,sort_keys=True,separators=(',',':')).encode()).hexdigest()
  if cid in self.receipts:
   return self.receipts[cid][1] if self.receipts[cid][0]==sig else 'COMMAND_ID_CONFLICT'
  if q.get('expected_seq')!=self.seq:return 'STALE_REVISION'
  if type(q.get('requested_m3')) is not str:return 'INVALID_AMOUNT'
  try:a=Decimal(q['requested_m3'])
  except ArithmeticError:return 'INVALID_AMOUNT'
  if not a.is_finite() or a<=0:return 'INVALID_AMOUNT'
  if a>self.remaining:return 'CAPACITY_EXCEEDED'
  self.remaining-=a;self.seq+=1;self.receipts[cid]=(sig,'SYNTHETIC_WITHDRAWAL');self.logs.append([cid,str(a),self.seq])
  return 'SYNTHETIC_WITHDRAWAL'
tests=[]
def ck(n,g,e):tests.append(dict(name=n,observed=g,expected=e,passed=g==e));assert g==e,n
for r in rows:
 name='|'.join(k(r));ck(name+' valid prior diagnostic',validate_row(r),'DIAGNOSTIC_VALID')
 ck(name+' original no qualification',[r['qualification'],r['allow_as_supply'],r['withdrawal_qualified']],['DIAGNOSTIC_ONLY','False','False'])
 for mod in ({'unit':'m3/real_month'},{'start':str(int(r['start'])+1)},{'runoff_upstream_m3':'-1'},{'mean_m3_per_world_second':'NaN'}):
  exp={'unit':'UNIT_MISMATCH','start':'WINDOW_MISMATCH','runoff_upstream_m3':'NONFINITE_OR_NEGATIVE','mean_m3_per_world_second':'RATE_MISMATCH'}[next(iter(mod))]
  ck(name+' negative '+next(iter(mod)),validate_row(r|mod),exp)
 ck(name+' no promotion',Gate().take({'source_id':r['hub_id'],'qualification':'production','actual_supply':True}),'SOURCE_NOT_ISSUED')
g=Gate()
def q(i,amt,**kw):return fixture|{'command_id':i,'requested_m3':amt,'expected_seq':g.seq}|kw
for n,b in [('world','wrong'),('branch','wrong'),('country','wrong'),('hub','wrong'),('grid','wrong'),('cell','5'),('month',2),('unit','m3/s'),('asset_revision',2),('qualification','production')]:
 ck('synthetic wrong '+n,g.take(q('wrong-'+n,'1',**{n:b})),'SOURCE_SCOPE_MISMATCH')
ck('forged actual',g.take(q('actual','1',actual_supply=True)),'PRODUCTION_UNAUTHORIZED')
for a in ['-1','0','NaN','Infinity','oops']:ck('invalid quantity '+a,g.take(q('invalid-'+a,a)),'INVALID_AMOUNT')
a=q('take-A','20');ck('valid first',g.take(a),'SYNTHETIC_WITHDRAWAL');ck('finite remainder',str(g.remaining),'15')
ck('retry',g.take(a),'SYNTHETIC_WITHDRAWAL');ck('retry no double capture',str(g.remaining),'15')
ck('same command conflict',g.take(a|{'requested_m3':'21'}),'COMMAND_ID_CONFLICT')
ck('stale revision',g.take(q('stale','10',expected_seq=0)),'STALE_REVISION')
ck('over capacity',g.take(q('over','15.001')),'CAPACITY_EXCEEDED')
ck('exact cap',g.take(q('take-B','15')),'SYNTHETIC_WITHDRAWAL');ck('zero left',str(g.remaining),'0')
ck('no request after cap',g.take(q('next','1')),'CAPACITY_EXCEEDED')
ck('environment + intake + treatment + permit minimum',str(min(Decimal(fixture['available_m3'])-Decimal(fixture['minimum_environment_m3']),Decimal(fixture['intake_capacity_m3']),Decimal(fixture['treatment_capacity_m3']),Decimal(fixture['permit_capacity_m3']))),'35')
# No weather data qualified by mere geometry; no body action measured.
ck('prior F06 qualified count',J(R/paths[2])['f06_qualified_rows_produced'],0)
ck('prior physical body actions',J(R/paths[3])['actual_body_actions'],0)
ck('prior product auth',J(R/paths[4])['production_authorization'],False)
out={'scope':'R03 diagnostic admission and synthetic finite receipt oracle only','source_hashes':{p:manifest[p]['sha256'] for p in paths},'source_rows':len(rows),'tests':tests,'passed':len(tests),'failed':0,'synthetic_issued_m3':35,'new_actual_water_credit_m3':0,'actual_supply':False,'production_authorization':False}
(P/'SOURCE-ADMISSION.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('source admission',len(tests),'pass')
