#!/usr/bin/env python3
from pathlib import Path
import sys,json,copy
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'w123-transport'))
from pairsafe import simulate_tours
base={'nodes':[{'id':'A'},{'id':'B'},{'id':'C'}],'edges':[dict(id='lift_ab',a='A',b='B',length_km=.04,grade=.5,modes=['walk'],access_class='lift',geometry_pass=True,stepfree_pass=True,lift_travel_ticks=6,lift_direction_headway_ticks=20,lift_cabin_capacity=2)],'facilities':[dict(id='SHOP',role='SHOP',node='B',persons_h=1200,concurrent=100,opening_min=[[0,120]]),dict(id='SHOP2',role='SHOP',node='A',persons_h=1200,concurrent=100,opening_min=[[0,120]])],'episodes':[dict(cohort_id='a',origin_zone='A',role='SHOP',persons=100,departure_hour=0,return_departure_hour=1),dict(cohort_id='b',origin_zone='B',role='SHOP',facility_id='SHOP2',persons=100,departure_hour=0,return_departure_hour=1),dict(cohort_id='c',origin_zone='C',role='SHOP',persons=3,departure_hour=0,return_departure_hour=1)]}
sc=dict(speed=1,edge_capacity=1,facility_capacity=1,stepfree_pct=50,lifts=True)
out={}
for name,delta in [('regular',{}),('outage',{'lift_outage':True}),('half_day_shutdown',{'lift_shutdown_windows_min':[[0,45]]}),('capacity_half',{'edge_capacity':.5}),('closed_site',{})]:
 c=copy.deepcopy(base)
 if name=='closed_site':c['facilities'][0]['persons_h']=0
 a=simulate_tours(c,dict(sc,**delta),horizon=180)
 assert a['totals']['requested_tours']==203
 assert a['totals']['home_returned']<=a['totals']['out_admitted']
 seen=set()
 for e in a['lift_events']:
  assert e['departure_tick'] not in seen;seen.add(e['departure_tick'])
  assert e['boarded']<= (1 if name=='capacity_half' else 2)
  assert e['arrival_tick']-e['departure_tick']==6
  assert e['departure_tick']%20== (0 if e['from_node']=='A' else 10)
  if name=='half_day_shutdown':assert e['departure_tick']>=45*12
 if name=='regular':assert a['totals']['home_returned']==200 and a['totals']['out_no_path']==3
 if name=='outage':assert a['totals']['home_returned']==0 and a['totals']['out_no_path']==203
 if name=='closed_site':assert a['totals']['home_returned']==100 and a['totals']['out_facility_queue']==100
 out[name]=a
(P/'lift-negative-tests.json').write_text(json.dumps(out,indent=2)+'\n')
print([(k,v['totals']['home_returned'],v['totals']['out_no_path'],v['lift_service']) for k,v in out.items()])
