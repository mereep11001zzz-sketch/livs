import hashlib,json,tempfile,subprocess,sys,copy
from pathlib import Path
P=Path(__file__).resolve().parent;W=P.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,v):p.write_text(json.dumps(v,sort_keys=True));return sha(p)
out={}
with tempfile.TemporaryDirectory(dir=P) as td:
 d=Path(td);cp=d/'contract.json';rp=d/'record.json';vp=d/'review.json';src=d/'source.bin';src.write_bytes(b'independent-fixture');h=sha(src);m=d/'metrics.json'
 def run(name,raw=None,op='eq',value=0,source=h,unit='count',selector=['n'],mut=None):
  m.write_text(raw if raw is not None else json.dumps({'n':0,'unit':unit,'source':source}))
  c={'candidate_id':'independent-v3','version':'3','required':[{'id':'numeric','kind':'numeric','scope':'fixture','criteria':[{'evidence':'e','selector':selector,'op':op,'expected':value,'unit_selector':['unit'],'unit':'count','source_selector':['source']}]}]}
  r={'candidate_id':'independent-v3','contract_sha256':'','producer':'P','execution_id':'fixture','source':{'path':src.name,'sha256':h},'tests':[{'id':'numeric','status':'PASS','kind':'numeric','scope':'fixture','evidence':[{'id':'e','path':m.name,'sha256':sha(m)}]}]}
  v={'candidate_id':'independent-v3','contract_sha256':'','record_sha256':'','source_sha256':h,'execution_id':'fixture','reviewer':'V','reviewed_gate_ids':['numeric'],'decision':'PASS'}
  if mut:mut(c,r,v)
  ch=dump(cp,c);r['contract_sha256']=ch;rh=dump(rp,r);v.update(contract_sha256=ch,record_sha256=rh);vh=dump(vp,v)
  proc=subprocess.run([sys.executable,str(P/'qualify-v3.py'),str(cp),str(rp),str(vp),str(d),ch,vh],capture_output=True,text=True)
  try:o=json.loads(proc.stdout)
  except ValueError:o={'stdout':proc.stdout,'stderr':proc.stderr}
  out[name]={'exit':proc.returncode,'result':o}
 def raw(n):return '{"n":'+n+',"unit":"count","source":"'+h+'"}'
 run('normal')
 run('infinity-eq',raw('Infinity'),value=float('inf'))
 run('overflow-json-number',raw('1e309'))
 run('nested-bool-v-int',raw('[false]'),value=[0])
 run('duplicate-metric-key','{"n":9,"n":0,"unit":"count","source":"'+h+'"}')
 run('wrong-unit',unit='mm')
 run('wrong-source',source='0'*64)
 run('numeric-overflow-int',raw('1'+'0'*400),op='ge',value=0)
 run('false-declared-metric-with-valid-metadata',raw('0'))
 # A malformed type should be rejected, but scalar equality strings/bools are supported.
 run('boolean-v-int',raw('false'),value=0)
 run('missing-unit-source-selectors',mut=lambda c,r,v: c['required'][0]['criteria'][0].pop('source_selector'))
(P/'v3-independent-test-results.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
for n,v in out.items():print(n,v['exit'],v['result'].get('failures',v['result'].get('error',v['result'].get('stderr','')[-120:])))
