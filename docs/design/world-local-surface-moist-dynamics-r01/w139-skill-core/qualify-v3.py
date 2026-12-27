"""Scope-bound evidence verifier; trust anchors must be supplied by an independent caller.
Never says formal skill approved; eligibility means a trusted pinned contract and review receipt match artifact evidence and declared criteria.
Usage: qualify-v3.py CONTRACT RECORD REVIEW ROOT CONTRACT_SHA TRUSTED_REVIEW_SHA
"""
import json,sys,hashlib,math,re
from pathlib import Path
H=re.compile(r'^[0-9a-f]{64}$')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def nonempty(x):return isinstance(x,str) and bool(x.strip())
def hex64(x):return isinstance(x,str) and H.fullmatch(x) is not None
def exact(d,keys):return isinstance(d,dict) and set(d)==set(keys)
def path_checked(root,p,h):
 if not nonempty(p) or not hex64(h):raise ValueError('invalid path/hash')
 f=(root/p).resolve(strict=True);f.relative_to(root)
 if not f.is_file() or sha(f)!=h:raise ValueError('evidence digest mismatch')
 return f
def lookup(x,p):
 if not isinstance(p,list) or not p:raise ValueError('invalid selector')
 for k in p:
  if isinstance(x,dict) and isinstance(k,str):x=x[k]
  elif isinstance(x,list) and isinstance(k,int) and not isinstance(k,bool) and k>=0:x=x[k]
  else:raise ValueError('selector mismatch')
 return x
def strict_read(p):
 def pairs(items):
  result={}
  for k,v in items:
   if k in result:raise ValueError('duplicate JSON key:'+k)
   result[k]=v
  return result
 def constant(v):raise ValueError('nonfinite JSON constant:'+v)
 def finite(x):
  if isinstance(x,float) and not math.isfinite(x):raise ValueError('nonfinite JSON number')
  if isinstance(x,list):
   for v in x:finite(v)
  if isinstance(x,dict):
   for v in x.values():finite(v)
 out=json.loads(p.read_text(),object_pairs_hook=pairs,parse_constant=constant)
 finite(out);return out
def compare(v,op,expected):
 if op=='eq':return type(v)==type(expected) and type(v) in (str,bool,int,float) and v==expected
 if op not in ('le','ge') or isinstance(v,bool) or isinstance(expected,bool) or not isinstance(v,(int,float)) or not isinstance(expected,(int,float)) or not math.isfinite(v) or not math.isfinite(expected):return False
 return v<=expected if op=='le' else v>=expected
def run(cpath,rpath,revpath,root,cpin,rpin):
 errs=[]
 def req(ok,msg):
  if not ok:errs.append(msg)
 c=strict_read(cpath);r=strict_read(rpath);rev=strict_read(revpath)
 req(hex64(cpin) and sha(cpath)==cpin,'untrusted_or_changed_contract')
 req(hex64(rpin) and sha(revpath)==rpin,'untrusted_or_changed_review')
 req(exact(c,['candidate_id','version','required']),'contract_schema')
 req(exact(r,['candidate_id','contract_sha256','producer','execution_id','source','tests']),'record_schema')
 req(exact(rev,['candidate_id','contract_sha256','record_sha256','source_sha256','execution_id','reviewer','reviewed_gate_ids','decision']),'review_schema')
 if errs:return errs
 for key in ['candidate_id','version']:req(nonempty(c[key]),'blank_contract_'+key)
 for key in ['candidate_id','producer','execution_id']:req(nonempty(r[key]),'blank_record_'+key)
 req(nonempty(rev['reviewer']) and rev['reviewer']!=r['producer'],'reviewer_not_independent_record')
 req(c['candidate_id']==r['candidate_id']==rev['candidate_id'],'candidate mismatch')
 req(r['contract_sha256']==rev['contract_sha256']==cpin,'contract pin mismatch')
 req(rev['record_sha256']==sha(rpath),'receipt not bound to record')
 req(rev['execution_id']==r['execution_id'],'execution mismatch')
 req(rev['decision']=='PASS','independent review not PASS')
 req(exact(r['source'],['path','sha256']),'source_schema')
 if not errs:
  path_checked(root,r['source']['path'],r['source']['sha256'])
  req(rev['source_sha256']==r['source']['sha256'],'source pin mismatch')
 if errs:return errs
 req(isinstance(c['required'],list) and len(c['required'])>0,'no required gates')
 req(isinstance(r['tests'],list),'tests_schema')
 req(isinstance(rev['reviewed_gate_ids'],list) and all(nonempty(x) for x in rev['reviewed_gate_ids']),'review_gate_schema')
 if errs:return errs
 contract={}
 for t in c['required']:
  if not exact(t,['id','kind','scope','criteria']) or not all(nonempty(t[k]) for k in ('id','kind','scope')) or not isinstance(t['criteria'],list) or not t['criteria']:errs.append('invalid contract gate');continue
  if t['id'] in contract:errs.append('duplicate contract gate')
  contract[t['id']]=t
 if errs:return errs
 req(len(rev['reviewed_gate_ids'])==len(contract) and set(rev['reviewed_gate_ids'])==set(contract),'incomplete independent review')
 seen=set()
 for t in r['tests']:
  if not exact(t,['id','status','kind','scope','evidence']) or not all(nonempty(t[k]) for k in ('id','status','kind','scope')):errs.append('invalid test schema');continue
  i=t['id']
  if i in seen or i not in contract:errs.append('duplicate/undeclared:'+i);continue
  seen.add(i);g=contract[i]
  req(t['status']=='PASS' and t['scope']==g['scope'] and t['kind']==g['kind'],'gate status/scope/kind:'+i)
  if not isinstance(t['evidence'],list) or not t['evidence']:errs.append('evidence missing:'+i);continue
  evidence={}
  for e in t['evidence']:
   if not exact(e,['id','path','sha256']) or not nonempty(e['id']) or e['id'] in evidence:errs.append('evidence schema:'+i);continue
   evidence[e['id']]=path_checked(root,e['path'],e['sha256'])
  for cr in g['criteria']:
   if not exact(cr,['evidence','selector','op','expected','unit_selector','unit','source_selector']) or not nonempty(cr['evidence']) or cr['evidence'] not in evidence:errs.append('criteria evidence unavailable:'+i);continue
   f=evidence[cr['evidence']]
   report=strict_read(f);v=lookup(report,cr['selector'])
   req(nonempty(cr['unit']) and lookup(report,cr['unit_selector'])==cr['unit'],'criterion unit mismatch:'+i)
   req(lookup(report,cr['source_selector'])==r['source']['sha256'],'criterion source pin mismatch:'+i)
   req(compare(v,cr['op'],cr['expected']),'criterion mismatch:'+i+':'+str(cr['selector']))
 req(seen==set(contract),'not all gates represented')
 return errs
def main():
 if len(sys.argv)!=7:return 2
 try:
  c,r,v,root=map(Path,sys.argv[1:5]);errs=run(c,r,v,root.resolve(strict=True),sys.argv[5],sys.argv[6])
  out={'eligible_by_pinned_evidence':not errs,'failures':errs,'statement':'Scope-bound evidence eligibility only. Out-of-band trust anchors and human/independent judgment of actual validity still required.'}
  print(json.dumps(out,indent=2));return 1 if errs else 0
 except (OSError,ValueError,TypeError,KeyError,IndexError,AttributeError) as e:
  print(json.dumps({'eligible_by_pinned_evidence':False,'error':str(e)}));return 2
if __name__=='__main__':raise SystemExit(main())
