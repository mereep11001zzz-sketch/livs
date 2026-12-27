import hashlib,json,tempfile,subprocess,sys,copy
from pathlib import Path
P=Path(__file__).resolve().parent;W=P.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,v):p.write_text(json.dumps(v,sort_keys=True));return sha(p)
def invoke(c,r,rev,d,root,cpin=None,rpin=None,rawc=None,rawrev=None):
 cp=d/'contract.json';rp=d/'record.json';vp=d/'review.json'
 dump(cp,c) if rawc is None else cp.write_text(rawc)
 h=sha(cp); r['contract_sha256']=h;rh=dump(rp,r)
 rev.update(contract_sha256=h,record_sha256=rh)
 dump(vp,rev) if rawrev is None else vp.write_text(rawrev)
 q=subprocess.run([sys.executable,str(P/'qualify-v2.py'),str(cp),str(rp),str(vp),str(root),cpin or h,rpin or sha(vp)],capture_output=True,text=True)
 try:o=json.loads(q.stdout)
 except ValueError:o={'stdout':q.stdout,'stderr':q.stderr}
 return {'exit':q.returncode,'result':o}
out={}
with tempfile.TemporaryDirectory(dir=P) as temp:
 d=Path(temp);src=d/'src.bin';src.write_bytes(b'fixture-only');m=d/'metrics.json';m.write_text('{"count":0}')
 def fixture(op='eq',expected=0,ev=m,selector=['count']):
  c={'candidate_id':'independent','version':'2','required':[{'id':'metric','kind':'numeric','scope':'diagnostic','criteria':[{'evidence':'e','selector':selector,'op':op,'expected':expected}]}]}
  r={'candidate_id':'independent','contract_sha256':'','producer':'P','execution_id':'fixture','source':{'path':src.name,'sha256':sha(src)},'tests':[{'id':'metric','status':'PASS','kind':'numeric','scope':'diagnostic','evidence':[{'id':'e','path':ev.name,'sha256':sha(ev)}]}]}
  v={'candidate_id':'independent','contract_sha256':'','record_sha256':'','source_sha256':sha(src),'execution_id':'fixture','reviewer':'V','reviewed_gate_ids':['metric'],'decision':'PASS'}
  return c,r,v
 def trial(n,raw,op='eq',expected=0,selector=['count'],mut=None,**kw):
  m.write_text(raw);c,r,v=fixture(op,expected,selector=selector)
  if mut:mut(c,r,v)
  out[n]=invoke(c,r,v,d,d,**kw)
 trial('fixture_good','{"count":0}')
 trial('finite_fail','{"count":3}',op='le',expected=0)
 trial('boolean_vs_numeric','{"count":false}',op='eq',expected=0)
 trial('nonfinite_le_rejected','{"count":Infinity}',op='le',expected=1)
 trial('nonfinite_eq_accepted','{"count":Infinity}',op='eq',expected=float('inf'))
 trial('nested_bool_equals_int','{"count":[false]}',expected=[0])
 trial('duplicate_metric_keys_last_wins','{"count":9,"count":0}')
 trial('unrelated_source_metric_valid_trusted_receipt','{"count":0,"source_sha256":"different-source","unit":"wrong"}')
 trial('metadata_source_identity_changed','{"count":0}',mut=lambda c,r,v:r['source'].update(sha256='f'*64))
 trial('trusted_review_gate_missing','{"count":0}',mut=lambda c,r,v:v.update(reviewed_gate_ids=[]))
 trial('untrusted_review_pin','{"count":0}',rpin='0'*64)
 trial('untrusted_contract_pin','{"count":0}',cpin='0'*64)
 trial('invalid_kind_selector','{"count":0}',selector=[True])
 # Real T scope-limited mechanical test based on saved result JSON; no claim of independent recomputation here.
 source=W/'w139-body/candidate-T.npz';metric=W/'w139-body/T-results.json';review_evidence=d/'T-visual.json';dump(review_evidence,{'status':'FAIL','original_report':sha(W/'w139-reference/visual-findings.md')})
 def e(p,id):return {'id':id,'path':str(p.relative_to(W)),'sha256':sha(p)}
 g={'id':'geometry-local','kind':'numeric','scope':'limited topology metrics only','criteria':[{'evidence':'measured','selector':['non2_edges'],'op':'eq','expected':0},{'evidence':'measured','selector':['same_orientation_edges'],'op':'eq','expected':0}]}
 c={'candidate_id':'T','version':'test-only','required':[g]};r={'candidate_id':'T','contract_sha256':'','producer':'mesh134','execution_id':'W139','source':{'path':str(source.relative_to(W)),'sha256':sha(source)},'tests':[{'id':g['id'],'status':'PASS','kind':g['kind'],'scope':g['scope'],'evidence':[e(metric,'measured')]}]};v={'candidate_id':'T','contract_sha256':'','record_sha256':'','source_sha256':sha(source),'execution_id':'W139','reviewer':'visual134','reviewed_gate_ids':[g['id']],'decision':'PASS'}
 out['actual_T_scope_only_numeric_record']=invoke(c,r,v,d,W)
 vis={'id':'appearance','kind':'visual-review','scope':'five actual views','criteria':[{'evidence':'review','selector':['status'],'op':'eq','expected':'PASS'}]}
 c['required'].append(vis);r['tests'].append({'id':'appearance','status':'FAIL','kind':vis['kind'],'scope':vis['scope'],'evidence':[e(review_evidence,'review')]});v.update(decision='FAIL',reviewed_gate_ids=[g['id'],vis['id']])
 out['actual_T_truthful_full_visual_FAIL']=invoke(c,r,v,d,W)
 r['tests'][1]['status']='PASS';v['decision']='PASS';out['actual_T_spoof_label_but_negative_visual_json']=invoke(c,r,v,d,W)
 # Contrived malicious evidence with newly forged receipt; independent external pin would prevent this attack.
 dump(review_evidence,{'status':'PASS','original_report':sha(W/'w139-reference/visual-findings.md')});r['tests'][1]['evidence']=[e(review_evidence,'review')];out['actual_T_spoof_json_new_untrusted_receipt_pin']=invoke(c,r,v,d,W)
(P/'v2-independent-test-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
for k,v in out.items():print(k,v['exit'],v['result'].get('failures',v['result'].get('error')))
