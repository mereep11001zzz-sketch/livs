"""No source service degradation: each individual checked against actual staffed
minutes and all remaining required role person-ticks; no candidate is reassigned."""
import gzip,json,pathlib,collections
import numpy as np
P=pathlib.Path(__file__).resolve().parent; B=P.parent
s=json.load(open(B/'w127-staff/exact-only/staff-duty-plan.json'));v=next(v for v in s['variants'] if v['scenario']=='exact_duration_matched_75pct')
r=json.load(gzip.open(B/'w128-daily/combined.json.gz','rt'));T=12;N=17280
rows=[];results=[];source=[]
for h in v['hubs']:
 hub=h['hub_id'];a=next(x for x in r['results'] if x['hub_id']==hub)
 arr={e['worker_id']:e['tick'] for e in a['staff_events'] if e['kind']=='arrive'}
 f={x['facility_id']:x for x in h['facilities']};op={};q={};m={}
 for fi,fx in f.items():
  req=fx['staff_by_role']
  if not req:continue
  o=np.zeros(N,bool)
  for x,y in fx['nominal_opening_min']:o[x*T:y*T]=True
  op[fi]=o
  for k in req:q[fi,k]=np.zeros(N,dtype=int)
 for w in h['workers']:
  if w['worker_id'] not in arr:continue
  paid=np.zeros(N,bool)
  for x,y in w['work_min']:paid[max(x*T,arr[w['worker_id']]):y*T]=True
  m[w['worker_id']]=paid
  q[w['facility_id'],w['skill']]+=paid
 for w in h['workers']:
  wid=w['worker_id']; fi=w['facility_id'];sk=w['skill']
  if wid not in m:
   rows.append({'hub':hub,'worker_id':wid,'status':'unreached, not proven spare'});continue
  paid=m[wid];requirement=f[fi]['staff_by_role'][sk];cur=q[fi,sk]
  useful=paid & op[fi] & (cur<=requirement)
  if useful.any():
   rows.append({'hub':hub,'worker_id':wid,'status':'source coverage would be degraded','loss_min':float(useful.sum()/T)});continue
  # source would lose no required coverage in sampled realized minutes; not qualification/availability or safe under changed traffic
  matches=[]
  for (di,k),d in q.items():
   if k!=sk or di==fi:continue
   req=f[di]['staff_by_role'][k]
   planned=np.zeros(N,bool)
   for x,y in w['work_min']:planned[x*T:y*T]=True
   gain=planned & op[di] & (d<req)
   if gain.any():matches.append({'target':di,'optimistic_gap_ticks':int(gain.sum())})
  rows.append({'hub':hub,'worker_id':wid,'status':'isolated source nominal surplus; no verified transfer','possible_destinations':matches})
 c=collections.Counter(x['status'] for x in rows if x['hub']==hub)
 source.append({'hub':hub,'local_worker_count':h['local_worker_count_exact'],'facility_workers':len(h['workers']),'ordinary_work_remaining':sum(x['remaining_persons'] for x in h['ordinary_work_cohorts']),'non_tour_population':a['population_urban']-a['totals']['requested_tours'],'unassigned_ids':len(h['unassigned_worker_ids']),'statuses':dict(c)})
results={'scope':'One-at-a-time removal from realized W128 staff coverage, no transfer, no claim of consent/qualification or destination arrival. Cannot sum simultaneous surplus candidates. Existing non-tour residents and ordinary WORK cohort persons are NOT confirmed workforce.','source':source,'rows':rows}
(P/'source-audit.json').write_text(json.dumps(results,indent=2)+'\n')
print(source)
