import sys,json,gzip,collections,copy,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent; B=P.parent
sys.path.insert(0,str(B/'w127-daily'));import replay as r
from profiles import profile_routes
from sim import shortest
raw=json.load(gzip.open(B/'w127-daily/combined-exact-only.json.gz','rt'))
staff_file=B/'w127-staff/exact-only/staff-duty-plan.json'
station_file=B/'w127-station/flow-expanded.json'
utility_file=B/'w127-utility/flow-expanded/utility-scenarios.json'
staff={h['hub_id']:h for h in next(v for v in r.load(staff_file)['variants'] if v['scenario']=='exact_duration_matched_75pct')['hubs']}
utility={h['hub_id']:h for h in next(v for v in r.load(utility_file)['scenarios'] if v['scenario_id']=='normal')['hubs']}
access=r.station_access(station_file);facs=r.load(r.F)['facilities'];sc=dict(r.BASE)
R={a['hub_id']:a for a in raw['results']}
def city(h):
 c=r.old.build_city(h);r.old.edge_updates(c,h,access);r.old.facility_updates(c,h,facs)
 if h in staff:r.staff_update(c,h,staff[h],sc)
 r.utility_update(c,h,utility.get(h));return c
def diagnostic(h,c):
 a=R[h];by={e['cohort_id']:e for e in c['episodes']};req=collections.Counter();wait=collections.Counter();admit=collections.Counter();nop=collections.Counter()
 fail=[]
 for cid,v in a['by_cohort'].items():
  f=by[cid]['facility_id'];req[f]+=v['requested_tours'];wait[f]+=v.get('out_facility_queue',0);admit[f]+=v.get('out_admitted',0);nop[f]+=v.get('out_no_path',0)
  if v.get('out_facility_queue'):fail.append(dict(cohort=cid,facility_id=f,role=by[cid]['role'],origin=by[cid]['origin_zone'],count=v['out_facility_queue'],request=v['requested_tours']))
 rows=[]
 for f in c['facilities']:
  fid=f['id'];rows.append(dict(facility_id=fid,role=f.get('role',fid),requested=req[fid],wait=wait[fid],admitted=admit[fid],no_path=nop[fid],persons_h=f['persons_h'],concurrent=f.get('concurrent'),peak=a['peak_concurrent'].get(fid,0),opening_min=sum(b-a for a,b in f['opening_min']),staff_gate_min=a['staff_gate_ticks'].get(fid,0)/12,staff_gate_fail_min=a['staff_gate_fail_ticks'].get(fid,0)/12,utility_gate_fail_min=a['utility_gate_fail_ticks'].get(fid,0)/12,service_gate_min=a['service_gate_ticks'].get(fid,0)/12))
 return {'hub_id':h,'facilities':rows,'failed_cohorts':fail}
if __name__=='__main__':
 ds=[diagnostic(h,city(h)) for h in R];(P/'diagnosis.json').write_text(json.dumps(ds,indent=2))
 for d in ds:
  if d['hub_id'] in ('N18-U04','N21-U05'):
   for f in d['facilities']:print(d['hub_id'],f)
