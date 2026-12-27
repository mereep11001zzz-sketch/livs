from pathlib import Path
import json, tempfile, subprocess, sys, hashlib, copy
P=Path(__file__).resolve().parent;W=P.parent
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(c,r,root,folder):
 cp=folder/'contract.json';rp=folder/'record.json';cp.write_text(json.dumps(c,sort_keys=True))
 if isinstance(r,dict):r['contract_sha256']=digest(cp)
 rp.write_text(json.dumps(r,sort_keys=True))
 q=subprocess.run([sys.executable,str(P/'qualify.py'),str(cp),str(rp),str(root)],capture_output=True,text=True)
 try:out=json.loads(q.stdout)
 except ValueError:out={'stdout':q.stdout,'stderr':q.stderr}
 return {'exit':q.returncode,'result':out}
def spec():
 return {'candidate_id':'fresh-F01','required':[{'id':'shape','kind':'actual-render','scope':'local 5 views'},{'id':'mechanical','kind':'measurement','scope':'closed manifold'}]}
def rec(e):
 return {'candidate_id':'fresh-F01','producer':'alpha','reviewer':'beta','source_sha256':'a'*64,'execution_id':'new-fixture','tests':[{'id':x['id'],'kind':x['kind'],'scope':x['scope'],'status':'PASS','evidence':[e]} for x in spec()['required']]}
results={}
with tempfile.TemporaryDirectory(dir=P) as t:
 d=Path(t);root=d/'evidence';root.mkdir(); p=root/'placeholder.txt';p.write_text('not a render or measurement; arbitrary text')
 e={'path':p.name,'sha256':digest(p)}
 def trial(name,mut=lambda c,r:None):
  c=spec();r=rec(e);mut(c,r);results[name]=run(c,r,root,d)
 trial('spoof_generic_same_file_reused_valid_hash')
 trial('missing_test',lambda c,r:r['tests'].pop())
 trial('missing_evidence',lambda c,r:r['tests'][0].update(evidence=[]))
 trial('wrong_hash',lambda c,r:r['tests'][0].update(evidence=[dict(e,sha256='0'*64)]))
 trial('wrong_scope',lambda c,r:r['tests'][0].update(scope='global'))
 trial('duplicate',lambda c,r:r['tests'].append(copy.deepcopy(r['tests'][0])))
 trial('same_reviewer',lambda c,r:r.update(reviewer='alpha'))
 trial('arbitrary_contract_and_record_reducing_scope',lambda c,r:(c.update(required=[dict(c['required'][0],scope='one pixel')]),r.update(tests=[dict(r['tests'][0],scope='one pixel')])))
 trial('missing_kind_scope_in_both',lambda c,r:([x.pop(k)for x in c['required']for k in ['kind','scope']],[x.pop(k)for x in r['tests']for k in ['kind','scope']]))
 trial('malformed_tests_object',lambda c,r:r.update(tests={'id':'x'}))
 trial('malformed_required_int',lambda c,r:c.update(required=7))
 trial('malformed_test_id_list',lambda c,r:r['tests'][0].update(id=['x']))
 trial('malformed_reviewer_mapping',lambda c,r:r.update(reviewer={'name':'beta'}))
 outside=d/'outside.txt';outside.write_text('outside');trial('path_escape',lambda c,r:r['tests'][0].update(evidence=[{'path':'../outside.txt','sha256':digest(outside)}]))
 trial('same_source_no_actual_file',lambda c,r:r.update(source_sha256='e'*64,execution_id='made-up'))
 c={'candidate_id':'W139-T','required':[{'id':'shape','kind':'actual-render','scope':'local five-view continuity'},{'id':'mechanical','kind':'measurement','scope':'local mesh topology and face direction'},{'id':'internal','kind':'measurement','scope':'same-coordinate internal support'}]}
 def ev(p): return {'path':str(p.relative_to(W)),'sha256':digest(p)}
 r={'candidate_id':'W139-T','producer':'mesh134','reviewer':'visual134','source_sha256':digest(W/'w139-body/candidate-T.npz'),'execution_id':'WORLD139-independent-recheck','tests':[{'id':'shape','kind':'actual-render','scope':'local five-view continuity','status':'FAIL','evidence':[ev(W/'w139-reference/WORLD139-matched-wide.jpg'),ev(W/'w139-reference/visual-findings.md')]},{'id':'mechanical','kind':'measurement','scope':'local mesh topology and face direction','status':'PASS','evidence':[ev(W/'w139-body/T-results.json')]}]}
 results['actual_T_independent_record']=run(c,r,W,d)
 r['tests'][0]['status']='PASS';r['tests'].append({'id':'internal','kind':'measurement','scope':'same-coordinate internal support','status':'PASS','evidence':[ev(W/'w139-reference/visual-findings.md')]})
 results['actual_T_falsely_marked_pass']=run(c,r,W,d)
(P/'independent-test-results.json').write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n')
for k,v in results.items():print(k,v['exit'],v['result'].get('failures',v['result'].get('error')))
