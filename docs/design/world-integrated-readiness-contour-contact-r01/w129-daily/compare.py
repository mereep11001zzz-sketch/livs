"""Matched demand, roster identity, cohort accounting and actual queue wait summary."""
import gzip,json,hashlib,collections
from pathlib import Path
P=Path(__file__).resolve().parent;B=P.parent
def read(tag):return json.loads(gzip.decompress((P/(tag+'.json.gz')).read_bytes()))
def matched(r):
 out=collections.Counter()
 for a in r['results']:
  # WORK assignments replace IDs but maintain original cohorts and participant counts.
  for cid,d in a['by_cohort'].items():out[a['hub_id'],cid.split('#')[0]]+=d['requested_tours']
 return out
def summarise(tag):
 x=read(tag);tot=collections.Counter();gates=collections.Counter();staff_ids=set();station_wait=0
 for a in x['results']:
  tot.update(a['totals'])
  staff_ids.update((a['hub_id'],k) for k in a['staff_outcomes'])
  for field in ['staff_gate_ticks','staff_gate_fail_ticks','service_gate_ticks','utility_gate_fail_ticks','public_service_interruption_person_ticks']:
   gates[field]+=sum(a[field].values())
  tot['staff_assigned']+=a['staff_workers'];tot['staff_reached']+=a['staff_arrived'];tot['staff_on_time']+=a['staff_full_work_span'];tot['staff_home']+=a['staff_tours_returned']
  tot['lift_boardings']+=sum(v['boardings'] for v in a['lift_service'].values())
  tot['lift_wait_person_ticks']+=sum(v['wait_person_ticks'] for v in a['lift_service'].values())
  tot['all_edge_wait_person_ticks']+=sum(v['wait_person_ticks'] for v in a['edge_load'])
  station_wait+=sum(a['station_wait_ticks_proxy'].values())
 return dict(tag=tag,totals=dict(tot),gates_minutes={k:v/12 for k,v in gates.items()},station_blocking_proxy=station_wait,staff_ids=sorted(staff_ids))
if __name__=='__main__':
 import sys
 tags=sys.argv[1:] or [p.name[:-8] for p in sorted(P.glob('*.json.gz'))]
 base=read('baseline');demand=matched(base);base_summary=summarise('baseline')
 assert sum(demand.values())==7414
 rows=[]
 for tag in tags:
  x=read(tag);assert matched(x)==demand,tag
  r=summarise(tag)
  assert r['staff_ids']==base_summary['staff_ids'],tag
  r.pop('staff_ids')
  # Compare residents' requested roles and step-free counts, not just totals.
  for a,b in zip(x['results'],base['results']):
   assert a['hub_id']==b['hub_id']
   for group in ('by_profile','by_role'):
    assert {k:v['requested_tours'] for k,v in a[group].items()}=={k:v['requested_tours'] for k,v in b[group].items()},(tag,a['hub_id'],group)
  rows.append(r)
 (P/'comparison.json').write_text(json.dumps(dict(baseline_gzip_sha256=hashlib.sha256((P/'baseline.json.gz').read_bytes()).hexdigest(),matched_cohorts=len(demand),matched_assigned_worker_ids=len(base_summary['staff_ids']),rows=rows),indent=2)+'\n')
 for r in rows:print(r['tag'],{k:r['totals'][k] for k in ['home_returned','staff_reached','staff_on_time','staff_home','all_edge_wait_person_ticks']})
