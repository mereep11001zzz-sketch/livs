from diagnose import *
import time
# Candidate transfer only from all-wait cohorts, present same-role, reached by both required profiles.
# No automatic changes for direct work/school: conditional enrollment/employer consent case.
def mappings(mode):
 rows=[]
 for h in ('N18-U04','N21-U05'):
  c=city(h);d=diagnostic(h,c);fs={f['id']:f for f in c['facilities']};g={p:profile_routes({n['id']:n for n in c['nodes']},c['edges'],p,sc) for p in ('ordinary','stepfree')};gd={f['facility_id']:f for f in d['facilities']};eps={e['cohort_id']:e for e in c['episodes']}
  load=collections.Counter()
  for x in d['failed_cohorts']:
   e=eps[x['cohort']]
   if e.get('staff') or x['count']!=e['persons']:continue
   if mode=='voluntary' and e['role'] not in ('SHOP','CLINIC'):continue
   p=e.get('profile_counts',r.split_count(e['persons'],(90,10)))
   candidates=[]
   for f in fs.values():
    fid=f['id']
    if f['role']!=e['role'] or fid==e['facility_id'] or gd[fid]['service_gate_min']<=0:continue
    costs=[shortest(g[a],e['origin_zone'],f['node'])[1] for a in g]
    if any(n>0 and v is None for n,v in zip(p,costs)):continue
    # Reserve remaining nominal concurrency for long dwells; no new capacity or arbitrary speed boost.
    if e['role'] in ('WORK','SCHOOL') and f['concurrent']-gd[fid]['peak']-load[fid]<e['persons']:continue
    # Existing short visits can share in sequence. Check full-day upper bound throughput; actual replay decides.
    if e['role'] in ('SHOP','CLINIC') and gd[fid]['admitted']+load[fid]+e['persons']>gd[fid]['service_gate_min']/60*f['persons_h']:continue
    candidates.append((sum(n*(v or 0) for n,v in zip(p,costs)),fid,costs))
   if not candidates:continue
   _,fid,costs=min(candidates);load[fid]+=e['persons']
   rows.append(dict(hub_id=h,cohort_id=e['cohort_id'],from_facility=e['facility_id'],facility_id=fid,role=e['role'],persons=e['persons'],profile_counts=p,route_ticks=costs))
 return rows
def sim(mode,ms):
 out=[]
 for h in ('N18-U04','N21-U05'):
  c=city(h);by={x['cohort_id']:x for x in c['episodes']}
  for x in ms:
   if x['hub_id']==h:by[x['cohort_id']]['facility_id']=x['facility_id']
  a=r.simulate_tours(c,sc);r.old.validate(c,a,sc)
  base=R[h]
  assert a['totals']['requested_tours']==base['totals']['requested_tours']
  assert a['by_role'].keys()==base['by_role'].keys()
  assert all(a['by_role'][p]['requested_tours']==base['by_role'][p]['requested_tours'] for p in a['by_role'])
  assert all(a['by_profile'][p]['requested_tours']==base['by_profile'][p]['requested_tours'] for p in a['by_profile'])
  row=dict(hub=h,totals=a['totals'],workers_reached=len([e for e in a['staff_events'] if e['kind']=='arrive']),moved=[dict(q,after=a['by_cohort'][q['cohort_id']]) for q in ms if q['hub_id']==h],service_gate_ticks=a['service_gate_ticks'],peak_concurrent=a['peak_concurrent'],by_cohort=a['by_cohort'],staff_events=a['staff_events'])
  out.append(row);print(mode,h,a['totals']['home_returned'],a['totals']['out_facility_queue'],flush=True)
 return out
if __name__=='__main__':
 for mode in ('voluntary','all_roles'):
  ms=mappings(mode);(P/(mode+'-mapping.json')).write_text(json.dumps({'mappings':ms},indent=2))
  print(mode,len(ms),sum(x['persons'] for x in ms),flush=True)
  out=sim(mode,ms);(P/(mode+'-replay.json.gz')).write_bytes(gzip.compress(json.dumps(out,separators=(',',':')).encode(),mtime=0))
