"""Independent schedule ledger checks; reconstruct deficit by source tick intervals."""
import json, gzip, pathlib, hashlib,collections,math,copy
import numpy as np
P=pathlib.Path(__file__).resolve().parent;B=P.parent
d=json.load(open(P/'vacancy-ledger.json')); src=json.load(open(P/'source-audit.json'))
checks=0
for p,sha in d['source_sha256'].items():assert hashlib.sha256((B/p).read_bytes()).hexdigest()==sha;checks+=1
N=17280;T=12
def validate(row):
 req=np.zeros(N,dtype=int)
 for k,windows in row['missing_by_count'].items():
  for a,b in windows:
   assert 0<=a<b<=N and not req[a:b].any();req[a:b]=int(k)
 cov=np.zeros(N,dtype=int);ids=set();paid=count=0
 for s in row['vacancy_slots']:
  assert s['vacancy_slot_id'] not in ids and s['multiplicity']>0 and int(s['multiplicity'])==s['multiplicity'];ids.add(s['vacancy_slot_id'])
  win=s['paid_windows_min'];assert 1<=len(win)<=2
  assert all(0<=a<b<=1440 and a%30==0 and b%30==0 and b-a<=240 for a,b in win)
  if len(win)==2:assert win[1][0]-win[0][1]>=30
  m=sum(b-a for a,b in win);assert m==s['paid_minutes'] and m<=480
  count+=s['multiplicity'];paid+=s['multiplicity']*m
  for a,b in win:cov[a*T:b*T]+=s['multiplicity']
 assert np.all(cov>=req)
 assert count==row['headcount_30min_grid'] and paid==row['paid_person_minutes'] and abs(req.sum()/T-row['target_gap_person_min'])<1e-7
 assert row['absolute_lower_bound_heads']<=count
 return len(req)+len(cov)+len(ids)
for row in d['rows']:checks+=validate(row)
assert len(src['rows'])==376
assert sum(x['statuses'].get('source coverage would be degraded',0) for x in src['source'])==369
assert sum(x['statuses'].get('unreached, not proven spare',0) for x in src['source'])==7
assert d['strict']['new_confirmed_candidates']==0 and d['strict']['workforce']==376 and d['strict']['normal_home_returns']+d['strict']['waiting_facility']+d['strict']['no_path']==d['strict']['demand']
neg=[]
r=next(r for r in d['rows'] if r['headcount_30min_grid'])
for key,fn in [('uncovered',lambda q:q.update(vacancy_slots=[])),('long duty',lambda q:q['vacancy_slots'][0].update(paid_windows_min=[[0,540]],paid_minutes=540)),('missing break',lambda q:q['vacancy_slots'][0].update(paid_windows_min=[[0,240],[240,480]],paid_minutes=480)),('wrong person-minute',lambda q:q.update(paid_person_minutes=1))]:
 q=copy.deepcopy(r);fn(q)
 try:validate(q)
 except AssertionError:neg.append(key)
 else:raise AssertionError(key)
(P/'audit.json').write_text(json.dumps({'checks':checks,'covered_5s_role_ticks':len(d['rows'])*N,'all_recruits_unconfirmed':True,'surplus_individual_diagnostic':369,'unreached_not_spare':7,'negative_mutations_rejected':neg},indent=2)+'\n')
print(checks,neg)
