"""Compare native integration with independent command-only Jolt execution and restoration."""
import json,csv,math,hashlib
from pathlib import Path
from collections import defaultdict
P=Path(__file__).resolve().parent;B=P.parent
spec=json.loads((B/'root/NATIVE-INPUT-CASES.json').read_text())
f=P/'results/native-pose.csv';rows={};rest=defaultdict(int)
for r in csv.DictReader(f.open()):
 key=(r['case'],int(r['tick']),int(r['body']));ph=r.pop('phase')
 if ph=='continuous': assert key not in rows;rows[key]=r
 else:assert rows[key]==r,(key,ph);rest[key[0],ph]+=1
checks=[]
def ck(n,c,d=None):checks.append(dict(name=n,passed=bool(c),detail=d))
m={}
for s in spec:
 n=s['name'];end=s['ticks'];tr=[json.loads(x) for x in (B/'contract/evidence'/n/'trace.jsonl').read_text().splitlines()]
 native=[r for r in tr if r.get('advanced')]
 assert len(native)==end
 err=0.;ferr=0.;pairdiff=0;cmd_diff=0;overlap=0;overlap_ticks=[];minsep=1e8
 for r in native:
  t=r['tick'];data=[rows[n,t,b] for b in range(4)]
  for b,idx in enumerate([2,5,3,4]):
   v=[float(data[b][k]) for k in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')]
   w=r['bodies'][idx]['pose'];err=max(err,max(abs(x-y) for x,y in zip(v,w)))
  a=data[0]
  p=[int(a[k+'_'+l]) for k in ('ar','aa','ab','ra','rb','boxes') for l in ('added','persisted')]
  pairdiff+=p!=r['pair_contacts']
  cmd_diff+=[float(a[k]) for k in ('cmd_vx','cmd_vz','cmd_rx','cmd_rz')]!=r['cmd']
  drive=[float(a[k+'_drive_N']) for k in ('aya','ren')]
  if 'drive_N' in r:ferr=max(ferr,max(abs(x-y) for x,y in zip(drive,r['drive_N'])))
  else:ferr=float('inf')
  if r['action']=='F' and (p[2] or p[3]) and (p[8] or p[9]) and min(drive)>1 and math.hypot(*r['cmd'][:2])>0 and math.hypot(*r['cmd'][2:])>0:
   overlap+=1;overlap_ticks.append(t)
  minsep=min(minsep,math.hypot(float(data[0]['x_mm'])-float(data[1]['x_mm']),float(data[0]['z_mm'])-float(data[1]['z_mm'])))
 ck(n+' 4 physical body poses exact',err==0.,err)
 ck(n+' all pair callback counts exact',pairdiff==0,pairdiff)
 ck(n+' driving commands exact',cmd_diff==0,cmd_diff)
 ck(n+' actual applied drive equal',ferr==0.,ferr if math.isfinite(ferr) else 'not logged')
 ck(n+' replay rows exact',rest[n,'replay']==4*(end+1),rest[n,'replay'])
 cuts=[(int(p.split('-')[1]),count)for(a,p),count in rest.items()if a==n and p.startswith('restore-')]
 ck(n+' all cut suffixes exact',bool(cuts) and all(c==4*(end-t)for t,c in cuts),len(cuts))
 m[n]=dict(ticks=end,pose_error=err,contacts_mismatch=pairdiff,actual_drive_error=ferr if math.isfinite(ferr) else None,overlap_direct_contact_and_drive=overlap,overlap_first_last=([overlap_ticks[0],overlap_ticks[-1]]if overlap_ticks else []),min_actor_separation_mm=minsep,cuts=len(cuts),committed=[dict(actor=r['actor'],receipt=r['receipt'],tick=r['tick'])for r in tr if r.get('result')=='committed'])
ck('A-main has overlapping independent direct drives',m['A-main19']['overlap_direct_contact_and_drive']>0,m['A-main19']['overlap_direct_contact_and_drive'])
result=dict(scope='Native commands alone re-executed using identical frozen Jolt engine, independent trace oracle; drive magnitude is not measured contact impulse.',checks=checks,checks_pass=sum(c['passed']for c in checks),checks_fail=sum(not c['passed']for c in checks),continuous_rows=len(rows),restored_rows=sum(c for(a,p),c in rest.items()if p.startswith('restore-')),cases=m,trace_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),production_authorization=False)
(P/'results/NATIVE-PROFILES-RESULT.json').write_text(json.dumps(result,indent=2)+'\n');print(result['checks_pass'],result['checks_fail'],result['continuous_rows'],result['restored_rows'])
for c in checks:
 if not c['passed']:print('FAIL',c)
assert result['checks_fail']==0
