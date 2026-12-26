"""Compare outcome counts and exact duty slot identities; no synthetic individual identities for nonstaff."""
from pathlib import Path
import collections as C,json,gzip
P=Path(__file__).parent;B=P.parent
def load(p):return json.load(open(p))
def read(p):return json.load(gzip.open(p,'rt'))
def staff(ra):
 sc=ra['parameters'];f=next(k for k in ra['source_sha256'] if 'staff-duty-plan' in k)
 v=next(v for v in load(B/f)['variants'] if v['geometry_case']=='station' and v['scenario']==sc['scenario'])
 return {w['worker_id']:w for h in v['hubs'] for w in h['workers']}
def cohorts(ra):
 return {(r['hub_id'],k):v for r in ra['results'] for k,v in r['by_cohort'].items()}
def evs(ra):
 return {e['worker_id']:{e2['kind']:e2['tick'] for e2 in r['staff_events'] if e2['worker_id']==e['worker_id']} for r in ra['results'] for e in r['staff_events']}
def main():
 base=read(P/'baseline.json.gz');bc=cohorts(base);bs=staff(base);be=evs(base);out=[]
 for p in sorted(P.glob('*.json.gz')):
  x=read(p);xc=cohorts(x);xs=staff(x);xe=evs(x)
  assert xc.keys()==bc.keys() and bs.keys()==xs.keys()
  for wid,w in xs.items():
   assert all(w[k]==bs[wid][k] for k in ('shift_start_min','shift_end_min','work_min','facility_id','origin_zone','depart_min','skill'))
  d=C.Counter();nd=C.Counter(); improved=[];regress=[]
  for k,a in bc.items():
   c=xc[k];assert a['requested_tours']==c['requested_tours']
   for h in ('home_returned','out_no_path','out_facility_queue','return_edge_queue','out_edge_queue','activity_end'):
    dv=c.get(h,0)-a.get(h,0);d[h]+=dv
    if h=='home_returned' and dv>0: improved.append({'hub':k[0],'cohort':k[1],'plus':dv})
    elif h=='home_returned' and dv<0:regress.append({'hub':k[0],'cohort':k[1],'minus':-dv})
  common={k for k in be if k in xe and 'arrive'in be[k] and 'arrive'in xe[k]}
  delta=[(xe[k]['arrive']-be[k]['arrive'])/12 for k in common]
  out.append(dict(tag=p.name[:-8],deltas=dict(d),home_gain_cohorts=improved,home_loss_cohorts=regress,same_staff_duty_ids=len(bs),staff_newly_arrived=len(set(xe)-set(be)),staff_lost_arrivals=len(set(be)-set(xe)),both_arrival_workers=len(common),arrival_earlier_min=sum(-x for x in delta if x<0),arrival_later_min=sum(x for x in delta if x>0),aggregate_arrival_delta_min=sum(delta),max_later_min=max(delta,default=0)))
 (P/'cohort-audit.json').write_text(json.dumps(out,indent=2)+'\n')
 print([(r['tag'],r['deltas'],r['staff_newly_arrived'],r['staff_lost_arrivals']) for r in out])
if __name__=='__main__':main()
