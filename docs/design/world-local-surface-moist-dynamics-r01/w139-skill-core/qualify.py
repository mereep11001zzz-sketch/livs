"""Project candidate gate. Never certifies scientific truth or visual quality; enforces evidence completeness, integrity and exact contract.
Usage: python qualify.py contract.json record.json evidence-root
Exit 0 = eligible under declared contract only; 1 = blocked; 2 = invalid invocation.
"""
import json,sys,hashlib,re
from pathlib import Path
HEX=re.compile(r'^[0-9a-f]{64}$')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def qualify(contract, record, root, expected_sha):
 failures=[]
 def fail(x): failures.append(x)
 if record.get('contract_sha256')!=expected_sha:fail('contract_changed')
 if record.get('candidate_id')!=contract.get('candidate_id') or not contract.get('candidate_id'):fail('candidate_mismatch')
 if not record.get('producer') or not record.get('reviewer') or record.get('producer')==record.get('reviewer'):fail('reviewer_not_independent_record')
 if not HEX.fullmatch(str(record.get('source_sha256',''))):fail('source_version_unpinned')
 if not record.get('execution_id'):fail('run_unidentified')
 required=contract.get('required',[])
 if not required:fail('empty_contract')
 req={}
 for row in required:
  i=row.get('id')
  if not i or i in req:fail('duplicate_or_empty_contract_id')
  req[i]=row
 tests=record.get('tests',[]); seen=set()
 for t in tests:
  i=t.get('id')
  if i in seen:fail('duplicate_test:'+str(i))
  seen.add(i)
  if i not in req:fail('undeclared_test:'+str(i));continue
  c=req[i]
  if t.get('status')!='PASS':fail('not_pass:'+str(i))
  if t.get('kind')!=c.get('kind'):fail('wrong_evidence_kind:'+str(i))
  if t.get('scope')!=c.get('scope'):fail('wrong_scope:'+str(i))
  paths=t.get('evidence',[])
  if not isinstance(paths,list) or not paths:fail('missing_evidence:'+str(i));continue
  for a in paths:
   try:
    p=(root/a['path']).resolve(strict=True);p.relative_to(root)
    if not p.is_file() or not HEX.fullmatch(str(a.get('sha256',''))) or digest(p)!=a['sha256']:fail('bad_hash:'+str(i))
   except (OSError,ValueError,KeyError,TypeError):fail('missing_or_outside_evidence:'+str(i))
 for r in req:
  if r not in seen:fail('missing_required:'+str(r))
 # Do not promote global skill status here; reviewer identity/meaning, thresholds and evidence have to be verified independently.
 return {'candidate_id':contract.get('candidate_id'),'eligible_by_record':not failures,'failures':failures,'required_count':len(req),'statement':'Eligibility under the frozen declared scope only; not independent proof or installation.'}
def main():
 if len(sys.argv)!=4: return 2
 try:
  p,q,root=map(Path,sys.argv[1:])
  result=qualify(json.loads(p.read_text()),json.loads(q.read_text()),root.resolve(strict=True),digest(p))
  print(json.dumps(result,ensure_ascii=False,indent=2));return int(not result['eligible_by_record'])
 except (OSError,ValueError,AttributeError,TypeError) as e:
  print(json.dumps({'eligible_by_record':False,'error':str(e)}));return 2
if __name__=='__main__':raise SystemExit(main())
