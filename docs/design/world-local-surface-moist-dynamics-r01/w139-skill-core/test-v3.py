import copy,json,hashlib,tempfile,subprocess,sys
from pathlib import Path
P=Path(__file__).resolve().parent
def dump(p,x):p.write_text(json.dumps(x,sort_keys=True));return hashlib.sha256(p.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory() as d:
 R=Path(d);cp=R/'c.json';rp=R/'r.json';vp=R/'v.json'
 src=R/'source.txt';src.write_text('source');h=hashlib.sha256(src.read_bytes()).hexdigest()
 ev=R/'measured.json';eh=dump(ev,{'intersections':0,'visual':'PASS','scope':'test','unit':'count','visual_unit':'decision','source_sha256':h})
 c={'candidate_id':'fixture','version':'1','required':[{'id':'geom','kind':'execution','scope':'fixture','criteria':[{'evidence':'metrics','selector':['intersections'],'op':'le','expected':0,'unit_selector':['unit'],'unit':'count','source_selector':['source_sha256']}]},{'id':'visual','kind':'visual-review','scope':'fixture','criteria':[{'evidence':'metrics','selector':['visual'],'op':'eq','expected':'PASS','unit_selector':['visual_unit'],'unit':'decision','source_selector':['source_sha256']}]}]}
 cpin=dump(cp,c)
 r={'candidate_id':'fixture','contract_sha256':cpin,'producer':'builder','execution_id':'local-fixture','source':{'path':'source.txt','sha256':h},'tests':[{'id':x['id'],'kind':x['kind'],'scope':x['scope'],'status':'PASS','evidence':[{'id':'metrics','path':'measured.json','sha256':eh}]} for x in c['required']]}
 def receipt(r,csha=cpin):
  rh=dump(rp,r)
  return {'candidate_id':'fixture','contract_sha256':csha,'record_sha256':rh,'source_sha256':h,'execution_id':'local-fixture','reviewer':'reviewer','reviewed_gate_ids':['geom','visual'],'decision':'PASS'}
 v=receipt(r);vpin=dump(vp,v);results=[]
 def invoke(name,r0=None,v0=None,c0=None,csha=cpin,vsha=None,expected=1):
  dump(cp,c if c0 is None else c0);r0=r if r0 is None else r0
  rv=receipt(r0,csha) if v0 is None else v0
  actual_v=dump(vp,rv)
  proc=subprocess.run([sys.executable,str(P/'qualify-v3.py'),str(cp),str(rp),str(vp),str(R),csha,actual_v if vsha is None else vsha],capture_output=True,text=True)
  out=json.loads(proc.stdout);assert (proc.returncode==0)==(expected==0),(name,proc.returncode,out)
  results.append({'case':name,'actual_exit':proc.returncode,'eligible':out.get('eligible_by_pinned_evidence'),'result':'PASS'})
 invoke('positive verified fixture',expected=0)
 for case,mut in [('scope omitted',lambda x:x['tests'][0].pop('scope')),('missing gate',lambda x:x['tests'].pop()),('FAIL label',lambda x:x['tests'][0].update(status='FAIL')),('unverified label',lambda x:x['tests'][1].update(status='NOT_VERIFIED')),('duplicate',lambda x:x['tests'].append(x['tests'][0])),('false candidate',lambda x:x.update(candidate_id='other')),('source string spoof',lambda x:x.update(source={'path':'source.txt','sha256':'f'*64})),('bad evidence digest',lambda x:x['tests'][0]['evidence'][0].update(sha256='f'*64)),('wrong kind',lambda x:x['tests'][0].update(kind='visual-review'))]:
  x=copy.deepcopy(r);mut(x);invoke(case,r0=x)
 for case,mut in [('reviewer malformed',lambda x:x.update(reviewer={'name':'reviewer'})),('review same producer',lambda x:x.update(reviewer='builder')),('review missing gate',lambda x:x.update(reviewed_gate_ids=['geom'])),('review FAIL',lambda x:x.update(decision='FAIL')),('unbound review',lambda x:x.update(record_sha256='f'*64))]:
  y=receipt(r);mut(y);invoke(case,v0=y)
 invoke('external contract pin changed',csha='f'*64)
 invoke('external review pin changed',vsha='f'*64)
 x=copy.deepcopy(c);x['required'].pop();invoke('reduced contract rejected by old pin',c0=x)
 # fabricate a numerical PASS label despite actual evidence; trusted review fixture says PASS, criterion still rejects.
 x=copy.deepcopy(r);ne=dump(ev,{'intersections':8,'visual':'PASS','unit':'count','visual_unit':'decision','source_sha256':h})
 for t in x['tests']:t['evidence'][0]['sha256']=ne
 invoke('numeric fail despite PASS label',r0=x)
 ne=dump(ev,{'intersections':0,'visual':'FAIL','unit':'count','visual_unit':'decision','source_sha256':h})
 for t in x['tests']:t['evidence'][0]['sha256']=ne
 invoke('visual report FAIL despite PASS label',r0=x)
 ne=dump(ev,{'intersections':'0','visual':'PASS','unit':'count','visual_unit':'decision','source_sha256':h})
 for t in x['tests']:t['evidence'][0]['sha256']=ne
 invoke('wrong numeric type',r0=x)
 ne=dump(ev,{'visual':'PASS','unit':'count','visual_unit':'decision','source_sha256':h})
 for t in x['tests']:t['evidence'][0]['sha256']=ne
 invoke('missing metric',r0=x)
 # additional candidate evidence challenges
 for name,report in [('wrong units',{'intersections':0,'visual':'PASS','unit':'mm','visual_unit':'decision','source_sha256':h}),('source mismatch',{'intersections':0,'visual':'PASS','unit':'count','visual_unit':'decision','source_sha256':'0'*64}),('nonfinite equal',{'intersections':0,'visual':float('inf'),'unit':'count','visual_unit':'decision','source_sha256':h}),('numeric 1e999',{'intersections':float('inf'),'visual':'PASS','unit':'count','visual_unit':'decision','source_sha256':h})]:
  ne=dump(ev,report)
  for t in x['tests']:t['evidence'][0]['sha256']=ne
  invoke(name,r0=x)
 ev.write_text('{"intersections":8,"intersections":0,"visual":"PASS","unit":"count","visual_unit":"decision","source_sha256":"'+h+'"}')
 ne=hashlib.sha256(ev.read_bytes()).hexdigest()
 for t in x['tests']:t['evidence'][0]['sha256']=ne
 invoke('duplicate measurement key',r0=x)
 (P/'gate-v3-test.json').write_text(json.dumps(results,indent=2));print(len(results),'expected outcomes')
