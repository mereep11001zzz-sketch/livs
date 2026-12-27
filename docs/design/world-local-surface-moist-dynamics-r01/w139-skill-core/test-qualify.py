import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
P=Path(__file__).resolve().parent
def H(b):return hashlib.sha256(b).hexdigest()
def invoke(c,r,root):
 cf=root/'contract.json';rf=root/'record.json'
 cf.write_text(json.dumps(c,sort_keys=True));rf.write_text(json.dumps(r,sort_keys=True))
 p=subprocess.run([sys.executable,str(P/'qualify.py'),str(cf),str(rf),str(root)],capture_output=True,text=True)
 return p.returncode,json.loads(p.stdout)
def make(c,ev):
 return {'candidate_id':c['candidate_id'],'producer':'creator','reviewer':'independent','source_sha256':'a'*64,'execution_id':'fixture-run','contract_sha256':H(json.dumps(c,sort_keys=True).encode()),'tests':[dict(x,status='PASS',evidence=[ev]) for x in c['required']]}
with tempfile.TemporaryDirectory() as d:
 root=Path(d); data=root/'evidence.txt';data.write_text('deterministic fixture\n')
 ev={'path':'evidence.txt','sha256':H(data.read_bytes())}
 c={'candidate_id':'fixture','required':[{'id':i,'kind':k,'scope':'fixture'} for i,k in [('normal','execution'),('negative','execution'),('holdout','independent-review'),('visual','visual-review'),('runtime','runtime')]]}
 r=make(c,ev); cases=[]
 def check(name,c0,r0,expected):
  status,output=invoke(c0,r0,root); assert status==expected,(name,status,output);cases.append({'case':name,'status':'PASS','eligible':output.get('eligible_by_record'), 'failure_reasons':output.get('failures',[])})
 check('all required PASS',c,r,0)
 for i in range(5):
  for s in ['FAIL','NOT_VERIFIED','PENDING','N/A']:
   x=copy.deepcopy(r);x['tests'][i]['status']=s;check(f'{c["required"][i]["id"]} {s}',c,x,1)
 for key,val in [('producer','independent'),('execution_id',''),('source_sha256','bad'),('candidate_id','other'),('contract_sha256','0'*64)]:
  x=copy.deepcopy(r);x[key]=val;check('invalid '+key,c,x,1)
 for op in ['missing','duplicate','wrong kind','wrong scope','bad hash','unknown path','empty evidence','undeclared','external path']:
  x=copy.deepcopy(r)
  if op=='missing': x['tests'].pop()
  elif op=='duplicate':x['tests'].append(x['tests'][0])
  elif op=='wrong kind':x['tests'][0]['kind']='visual-review'
  elif op=='wrong scope':x['tests'][0]['scope']='unrelated'
  elif op=='bad hash':x['tests'][0]['evidence'][0]['sha256']='0'*64
  elif op=='unknown path':x['tests'][0]['evidence'][0]['path']='missing.txt'
  elif op=='empty evidence':x['tests'][0]['evidence']=[]
  elif op=='undeclared':x['tests'][0]['id']='something_else'
  else:x['tests'][0]['evidence'][0]['path']='/etc/hosts'
  check(op,c,x,1)
 x=copy.deepcopy(c);x['required']=[];check('empty contract',x,make(x,ev),1)
 x=copy.deepcopy(c);x['required'].append(x['required'][0]);check('duplicate contract',x,make(x,ev),1)
 # Changed requirements reject old passing record.
 x=copy.deepcopy(c);x['required'][0]['scope']='new';check('changed contract',x,r,1)
 (P/'gate-qualification-test.json').write_text(json.dumps(cases,indent=2))
 print(len(cases),'test cases all expected.')
