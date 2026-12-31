"""Read-only source audit. Reruns old artificial validators in isolated copies; no product runtime."""
import json,csv,hashlib,os,re,shutil,tempfile,runpy,contextlib,io,copy
from collections import Counter
from pathlib import Path
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
root=Path(__file__).resolve().parent
src=root/'source'
def read(p):return json.loads(p.read_text())
def rows(p):
 with p.open() as f:return list(csv.DictReader(f,delimiter='\t'))
def write(name,rs):
 assert rs
 with (root/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
def dump(name,obj): (root/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def blob(p):
 b=p.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
specs=[
('f01-f02','18bf602a235e64089a7b40ee8e20cda51c2e7a21','verify-design-fixtures.py',0),
('f03-f09','ecd3760632a7a477cdd3df983a230b6ac87e3b8d','verify-design-fixtures.py',0),
('f04','8bf64a53f4b438cdbd6a6d91bebb0814bc8ef1e0','verify-design-fixtures.py',0),
('f05-f06-f10','c9f5850c94222ce95547edfb46a434f43b511fa4','verify.py',10),
('f07','d5da3be2e43ff3bc4bdb7817921d5306996704b4','build-and-verify.py',10),
('f08','1ed293f60ac4434f5b42fa80beb0e8c48570f0f3','build-and-verify.py',10),
('f11-f14-f17','4c596f743d91f27ecbd0f3e176ecff83d4268226','build-and-verify.py',12),
('f12-f13','cba2b8275d51229bcfef6de7436cfed7e10d7ba4','build-and-verify.py',12),
('f15-f16-f18','35b2b07cb022a722ff6ee5c31ad7b38c38160f31','build-and-verify.py',12)]
foundation=read(src/'foundation/dependency.json');nodes=foundation['foundation_nodes'];ids={x['id'] for x in nodes};waves=foundation['design_waves'];rank={n:i+1 for i,w in enumerate(waves) for n in w}
gates=read(src/'w130/production-dag.json');gateids={n['id'] for n in gates['nodes']}
assert ids=={f'F{i:02}' for i in range(1,19)} and len(rank)==18
assert all(rank[d]<rank[n['id']] for n in nodes for d in n['depends'])
assert gates==foundation['existing_gate_graph'] and len(gateids)==22
remaining=set(gateids);visited=set()
while remaining:
 ready={n['id'] for n in gates['nodes'] if n['id'] in remaining and set(n['depends'])<=visited}
 assert ready
 visited|=ready;remaining-=ready
assert next(n for n in gates['nodes'] if n['id']=='AUTH')['state']=='not_authorized'
depth=rows(src/'depth/depth-index.tsv');scope=rows(src/'scope/experience-groups.tsv');cross=rows(src/'depth/scope-crosswalk.tsv')
dr=rows(src/'foundation/depth-routing.tsv');sr=rows(src/'foundation/scope-routing.tsv');cr=rows(src/'foundation/chapter-routing.tsv');wr=rows(src/'foundation/wcf-routing.tsv');gr=rows(src/'foundation/gap-routing.tsv')
assert len(depth)==len(dr)==280 and len(scope)==len(cross)==len(sr)==311 and len(cr)==32 and len(wr)==70 and len(gr)==99
def index(rs,k):
 d={x[k]:x for x in rs};assert len(d)==len(rs);return d
didx=index(depth,'詳細度ID');dridx=index(dr,'詳細度ID');sidx=index(scope,'小項目ID');cidx=index(cross,'R03範囲ID');sridx=index(sr,'R03範囲ID');cps=index(cr,'経験章')
assert didx.keys()==dridx.keys();assert sidx.keys()==cidx.keys()==sridx.keys()
assert set(cps)=={f'{n:02}' for n in range(1,33)}
assert all(x['採用対象']==dridx[k]['採用対象'] and x['章']==dridx[k]['章'] and x['実装・実機']=='未判定' for k,x in didx.items())
assert all(x['小項目（採用範囲）']==cidx[k]['R03採用範囲の原文'] and x['現行章']==cidx[k]['章']==sridx[k]['章'] and cidx[k]['対応詳細度ブロック（D/B/Eは各本文の行動別）']==sridx[k]['詳細度ID参照'] for k,x in sidx.items())
def split(s):return {x.strip() for x in s.split(',') if x.strip()}
assert all(split(x['詳細度ID参照'])<=didx.keys() and split(x['詳細度ID参照']) for x in sr)
assert all(x['章の設計窓口'] in ids and split(x['章の接続基盤'])<=ids for x in dr)
assert all(x['設計窓口'] in ids and split(x['他章参照の窓口'])<=ids for x in sr)
assert all(x['共通基盤の主担当窓口'] in ids for x in wr)
assert all(split(x['設計窓口または既存ゲート'])<=ids|gateids for x in gr)
assert all(int(x['詳細度ブロック数'])==sum(d['章']==k for d in depth) and int(x['R03範囲行数'])==sum(d['現行章']==k for d in scope) for k,x in cps.items())
assert len(index(wr,'WCF決定ID'))==70 and len(index(gr,'元不足ID'))==99
reqs=[];cases=[];packages=[];schemas={};all_rids=set();all_cids=set();probes=[]
def probe(g,package,k,delta,pid,title):
 x=copy.deepcopy(g.get('base',g.get('b'))|g.get('cases',g.get('records'))[k]|delta) if package=='f05-f06-f10' else copy.deepcopy(g['b']|g['records'][k]|delta)
 # Expected is rejection under full intended contract. Here only previous local checker is applied.
 valid=g['validator'].is_valid({'kind':k,'record':x})
 sem=g.get('semantic',g.get('semantics'))
 accepted=bool(valid and sem(k,x))
 probes.append(dict(id=pid,package=package,record_type=k,issue=title,shape_valid=valid,local_accepted=accepted,full_contract_expected='reject or hold pending evidence',classification='uncovered_by_local_checker' if accepted else 'rejected_by_local_checker',input={'kind':k,'record':x}))
with tempfile.TemporaryDirectory(prefix='livs-audit-') as td:
 for n,sha,entry,integrated in specs:
  p=src/n; q=Path(td)/n;shutil.copytree(p,q)
  v=read(p/'verification.json');rr=rows(p/'requirements.tsv');cc=rows(p/'acceptance-cases.tsv')
  rid={x['要求ID'] for x in rr};assert not(all_rids&rid) and len(rid)==len(rr);all_rids|=rid
  cfield='試験ID' if '試験ID' in cc[0] else 'ケースID';rfield='対応要求' if '対応要求' in cc[0] else '要求ID'
  case_rids=set()
  for x in cc:
   referenced=split(x[rfield]);assert referenced<=rid and referenced;case_rids|=referenced
   case_id=n+':'+x[cfield];assert case_id not in all_cids;all_cids.add(case_id)
   assert '未実施' in x['状態'];cases.append(dict(package=n,case_id=case_id,requirements=x[rfield],status=x['状態'],expected=x.get('期待する結果',x.get('期待結果',''))))
  assert rid==case_rids
  for x in rr:reqs.append(dict(package=n,id=x['要求ID'],title=x['要求'],foundation=x['要求ID'][:3],scope='design; product untested'))
  os.chdir(q)
  try:
   with contextlib.redirect_stdout(io.StringIO()) as captured:g=runpy.run_path(str(q/entry))
  finally:os.chdir(root)
  new=read(q/'verification.json')
  expected=v.get('pass',v.get('matches',v.get('expected_matches')))
  got=new.get('pass',new.get('matches',new.get('expected_matches')))
  assert expected==got
  schemas[n]=read(p/'supplement.schema.json')
  packages.append(dict(package=n,commit=sha,requirements=len(rr),future_cases=len(cc),extra_integration_cases=integrated,core_types=len(schemas[n]['oneOf']),artificial_expected=expected,rerun_matches=got,report_exact_json_equal=(new==v),product_tests=0,schema_blob=blob(p/'supplement.schema.json'),schema_urn=schemas[n]['$id']))
  if n=='f05-f06-f10':
   a=copy.deepcopy(g['base']|g['cases']['AllocationCore']);z=copy.deepcopy(a);z['self']=g['ref']('record:second');z['reservation']=g['ref']('reservation:second')
   pair=[{'kind':'AllocationCore','record':v} for v in [a,z]]
   accepted=all(g['validator'].is_valid(x) and g['semantic'](x['kind'],x['record']) for x in pair)
   probes.append(dict(id='P11',package=n,record_type='AllocationCore pair',issue='同一資源・同一期間の二引当、人工capacity=1: 合計2',shape_valid=all(g['validator'].is_valid(x) for x in pair),local_accepted=accepted,full_contract_expected='reject overbooking at authority',classification='cross_record_test_required',input=pair))
   probe(g,n,'FulfillmentCore',{'state':'partial','committed':0,'remaining':10},'P01','部分提供なのに確定量0')
   probe(g,n,'AllocationCore',{'status':'consumed','used':0},'P02','消費済みだが使用量0、終端状態と量の対応')
  if n=='f07':
   reception=copy.deepcopy(g['b']|g['records']['ReceptionCore']);reception.update(access='denied',perception='none',fragment=None,understanding='none',observation=None,received_at=None)
   presentation=copy.deepcopy(g['b']|g['records']['PresentationCore']);presentation['self']=g['ref']('record:projection');presentation['reception']=reception['self']
   pair=[{'kind':'ReceptionCore','record':reception},{'kind':'PresentationCore','record':presentation}]
   accepted=all(g['validator'].is_valid(x) and g['semantics'](x['kind'],x['record']) for x in pair)
   probes.append(dict(id='P12',package=n,record_type='ReceptionCore + PresentationCore',issue='非許可受領を参照する許可済み投影',shape_valid=all(g['validator'].is_valid(x) for x in pair),local_accepted=accepted,full_contract_expected='reject unauthorized projection',classification='cross_record_test_required',input=pair))
   probe(g,n,'PresentationCore',{'status':'silent','audio':None},'P03','silentだが断片・字幕を残した状態（無音表示/字幕許可の区別を明記必要）')
  if n=='f08':
   attempt=copy.deepcopy(g['b']|g['records']['ActionAttemptCore']);attempt['self']=g['ref']('action:a')
   outcome=copy.deepcopy(g['b']|g['records']['OutcomeCore']);outcome['receipt']['command_id']='command:other'
   pair=[{'kind':'ActionAttemptCore','record':attempt},{'kind':'OutcomeCore','record':outcome}]
   accepted=all(g['validator'].is_valid(x) and g['semantics'](x['kind'],x['record']) for x in pair)
   probes.append(dict(id='P13',package=n,record_type='ActionAttemptCore + OutcomeCore',issue='同一actionを参照するoutcomeのreceiptが別command',shape_valid=all(g['validator'].is_valid(x) for x in pair),local_accepted=accepted,full_contract_expected='reject unrelated receipt',classification='cross_record_test_required',input=pair))
   probe(g,n,'ActionAttemptCore',{'state':'proposed','start':g['t'](5)},'P04','未実行候補と開始済み時刻を混在')
  if n=='f11-f14-f17':
   probe(g,n,'FacilityUseAssessmentCore',{'physical':'not_applicable'},'P05','実空間の利用で物理条件が適用外、適用根拠未解決')
   probe(g,n,'RuntimeMeasurement',{'kind':'product','result':'pass','observed_fps':1},'P06','計測証拠refだけで目標120に対する1FPS passを許す（閾値・認定別）')
  if n=='f12-f13':
   probe(g,n,'RepairRecordCore',{'removed':[g['ref']('part:a'),g['ref']('part:a')]},'P07','同一取り外し部品が同じ配列に重複')
   probe(g,n,'EnergyTransferCore',{'unit':'item'},'P08','補給量に汎用item、エネルギー/燃料の種類・量単位の適合未解決')
  if n=='f15-f16-f18':
   probe(g,n,'RegionalHandoffBundle',{'commit_seq':'3'},'P09','Transfer.commit_seqとbundle.commit_seqが不一致（意味・順序照合が必要）')
   a=copy.deepcopy(g['b']|g['records']['PopulationRepresentationCore']);z=copy.deepcopy(a);z['self']=g['ref']('record:second');z['region']=g['ref']('region:other')
   pair=[{'kind':'PopulationRepresentationCore','record':v} for v in [a,z]]
   accepted=all(g['validator'].is_valid(x) and g['semantics'](x['kind'],x['record']) for x in pair)
   probes.append(dict(id='P10',package=n,record_type='PopulationRepresentationCore pair',issue='別地域集約に明示個体IDが同時に重複',shape_valid=all(g['validator'].is_valid(x) for x in pair),local_accepted=accepted,full_contract_expected='reject overlapping explicit identity',classification='cross_record_test_required',input=pair))
# P03/P05/P06/P08/P09 warrant defined scope/applicability rather than unconditional schema rejection.
for p in probes:
 if p['id'] in ('P03','P05','P06','P08','P09'):
  p['classification']='ambiguous_boundary_requires_resolution'
  p['full_contract_expected']='explicit applicability/scope/units or sequence semantics; reject if inconsistent with resolved contract'
probes.sort(key=lambda p:p['id'])
by=Counter(r['foundation'] for r in reqs);assert set(by)==ids
assert len({p['schema_urn'] for p in packages})==9
# Resolve every static schema reference (not instance-level PayloadRef).
base_schema=read(src/'f01-f02/reference/world-contract.schema.json')
all_schema=[base_schema,*schemas.values()]
reg=Registry()
for schema in all_schema:
 Draft202012Validator.check_schema(schema)
 reg=reg.with_resource(schema['$id'],Resource.from_contents(schema))
def refs_in(node):
 if isinstance(node,dict):
  if '$ref' in node:yield node['$ref']
  for v in node.values():yield from refs_in(v)
 elif isinstance(node,list):
  for v in node:yield from refs_in(v)
schema_refs=[]
for schema in all_schema:
 for url in sorted(set(refs_in(schema))):
  try:
   reg.resolver(schema['$id']).lookup(url);ok=True
  except Exception:ok=False
  schema_refs.append(dict(schema=schema['$id'],ref=url,resolved=ok))
assert all(x['resolved'] for x in schema_refs)
write('schema-reference-audit.tsv',schema_refs)
write('packages.tsv',packages);write('requirements-index.tsv',reqs);write('acceptance-index.tsv',cases)
write('foundation-requirement-count.tsv',[dict(foundation=k,requirements=by[k],design_wave=rank[k],status='design detailed; product untested') for k in sorted(by)])
# Scope trace is routing/owner aggregate, not a per-action semantic proof.
index_by={k:','.join(r['id'] for r in reqs if r['foundation']==k) for k in ids}
write('depth-trace.tsv',[dict(x,lead_requirement_family=index_by[x['章の設計窓口']],trace_status='route and requirement family exist; specific product acceptance unverified') for x in dr])
write('scope-trace.tsv',[dict(x,lead_requirement_family=index_by[x['設計窓口']],trace_status='source text and detail references matched; individual product coverage unverified') for x in sr])
write('dependency-edges.tsv',[dict(source=d,target=n['id'],from_wave=rank[d],to_wave=rank[n['id']],meaning='design interface; not runtime execution barrier') for n in nodes for d in n['depends']])
write('w130-gate-inventory.tsv',[dict(id=n['id'],state=n['state'],depend=','.join(n['depends']),evidence=n['evidence'],scope=n['scope']) for n in gates['nodes']])
dump('adversarial-probes.json',probes)
summary=dict(chapters=len(cr),depth=len(depth),scope=len(scope),wcf=len(wr),gap=len(gr),foundation_nodes=len(ids),design_waves=len(waves),w130_nodes=len(gateids),w130_exact_graph_match=True,requirements=len(reqs),future_cases=len(cases),extra_integration_cases=sum(p['extra_integration_cases'] for p in packages),supplement_core_types=sum(p['core_types'] for p in packages),prior_artificial_matches=sum(p['artificial_expected'] for p in packages),rerun_matches=sum(p['rerun_matches'] for p in packages),exact_report_packages=sum(p['report_exact_json_equal'] for p in packages),product_tests_run=0,static_schema_unique_refs=len(schema_refs),static_schema_refs_resolved=sum(x['resolved'] for x in schema_refs),adversarial_probes=len(probes),local_accepted=sum(p['local_accepted'] for p in probes),authority='not_authorized',status='route coverage and prior artificial reruns only; new gaps open')
dump('summary.json',summary);print(summary)
