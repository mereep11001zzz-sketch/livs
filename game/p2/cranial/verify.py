"""Verify captured comparisons, including failures. Use normal Python 3.11."""
from pathlib import Path
import csv,json,math,hashlib
if not __debug__:raise RuntimeError('assertions required')
base=Path(__file__).resolve().parent
def check(folder,name,expected):
 data=list(csv.DictReader((folder/(name+'.csv')).open()))
 poses=list(map(json.loads,(folder/(name+'.jsonl')).read_bytes().splitlines()))
 assert len(data)==len(poses)==len({r['sample'] for r in data})==expected
 for q,r in zip(data,poses):
  assert q['sample']==r['stem'] and q['rig']==r['rig'] and q['sample_sha256']==r['digest']
  assert str(r['step'])==q['step'] and str(r['profile'])==q['profile']
 print(name,expected,{k:sum(int(r[k])>0 for r in data) for k in ['skin_pairs','outside','head_c1','jaw_skull','dens_c1','skin_fold']})
 return data,poses
def fit(data):
 assert all(int(q[k])==0 for q in data for k in ['skin_pairs','outside','head_c1','jaw_skull','dens_c1','skin_fold'])
 for side in ['left','right']:
  intervals=[float(q[side+'_mm']) for q in data]
  overlap=[float(q[side+'_area']) for q in data]
  assert min(intervals)>0 and max(intervals)<2 and min(overlap)>0
  assert min(float(r['jaw_'+side+'_mm']) for r in data)>0
  print(side,'spacing mm',min(intervals),max(intervals),'projected area mm2',min(overlap),max(overlap))
def controls():
 before,prior=check(base,'baseline',304)
 first,attempt=check(base,'first',304)
 final,poses=check(base,'revised',304)
 assert all(int(r['skin_pairs'])>0 for r in before)
 assert sum(int(r['skin_pairs'])>0 for r in first)==24
 assert sum(int(r['skin_fold'])>0 for r in first)==4
 for a,b,r in zip(prior,attempt,poses):
  for k in ['stem','action','parameters']:assert a[k]==b[k]==r[k]
  turn,opening=r['action'][:2]
  assert abs(r['yaw'][0]-turn)<1e-5 and abs(r['yaw'][1]-.4*turn)<1e-5
  assert abs(r['opening']-opening*(.158 if r['rig'][0]=='M' else .17))<1e-5
 for tag in ['M0','M1','F0','F1']:
  profile={(r['profile'],r['step']):r for r in poses if r['rig']==tag}
  assert len(profile)==76
  for i in range(18):
   count=10 if i==0 or i>=14 else 2
   assert all((i,j) in profile for j in range(count))
   if count==10:assert profile[i,0]['digest']==profile[i,9]['digest']
 fit(final)
 reg,trace=check(base,'axial',212)
 fit(reg)
 oral=[]
 for f in ['oral-before','oral-failed','oral-partial','oral']:
  data=list(csv.DictReader((base/(f+'.csv')).open()))
  keys=[(r['sex'],r['lod'],r['profile'],r['phase'],r['step']) for r in data]
  assert len(keys)==len(set(keys))==1056
  if oral:assert keys==oral
  oral=keys
  bad=[r for r in data if any(int(r[k])>0 for k in ['upper_skin','lower_skin','tongue_skin','upper_lower','lower_tongue','tongue_upper'])]
  folded=sum(int(r['pairs'])>0 for r in data)
  print(f,'affected oral and surface samples',len(bad),folded)
  if f=='oral':
   assert not bad and not folded and min(float(q['min_globe_mm']) for q in data)>0
  elif f=='oral-failed':assert len(bad)==528
  elif f=='oral-partial':assert len(bad)==0 and folded==2
  else:assert not bad and folded==70
 print('PASS reimport, matched poses and upper cervical motion')
if __name__=='__main__':controls()
