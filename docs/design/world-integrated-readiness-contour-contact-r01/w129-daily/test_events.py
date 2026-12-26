"""Small synthetic tests of presence-dependent admission and power closure, not new population."""
import sys
from pathlib import Path
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'w123-transport'))
from pairsafe import simulate_tours
base=dict(speed=1,edge_capacity=1,facility_capacity=1,stepfree_pct=0,lifts=True,paths=True,stairs=True,ramps=True)
def city():
 return {'nodes':[{'id':x} for x in ['A','B','X']],
  'edges':[{'id':'ab','a':'A','b':'B','length_km':.1,'grade':0,'modes':['walk'],'persons_h':{'walk':720}}],
  'facilities':[{'id':'SHOP','role':'SHOP','node':'B','persons_h':720,'concurrent':5,'opening_min':[[0,1440]],'staff_requirements':{'cashier':1}}],
  'episodes':[dict(cohort_id='worker1',worker_id='worker1',role='WORK',staff=True,skill='cashier',origin_zone='A',facility_id='SHOP',persons=1,profile_counts=[1,0],departure_hour=0,return_departure_hour=2,depart_min=0,shift_start_min=5,shift_end_min=120,work_min=[[5,60],[70,120]]),dict(cohort_id='customer',origin_zone='A',role='SHOP',facility_id='SHOP',persons=1,departure_hour=0,return_departure_hour=1)]}
if __name__=='__main__':
 import json
 c=city();a=simulate_tours(c,base);assert a['totals']['home_returned']==2 and a['staff_gate_ticks']['SHOP']==(55+50)*12
 c=city();c['episodes'][0]['origin_zone']='X';b=simulate_tours(c,base);assert b['totals'].get('home_returned',0)==0 and b['totals']['out_no_path']==1 and b['totals']['out_facility_queue']==1
 c=city();c['facilities'][0]['utility_windows']=[];d=simulate_tours(c,base);assert d['totals']['home_returned']==1 and d['totals']['out_facility_queue']==1 and d['utility_gate_fail_ticks']['SHOP']==105*12
 c=city();c['episodes'][0]['depart_min']=500;e=simulate_tours(c,base);assert e['totals']['home_returned']==1 and e['totals']['out_facility_queue']==1 and e['staff_summary']['SHOP']['late_after_duty']==1
 result={'pass':True,'cases':['qualified arrival and scheduled break','unreachable staff no customer admission','utilities closed even with staff','staff arrives after duty; return only actual trip, no service']}
 (P/'negative-tests.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
 # Mapping guard independent from full replay: preserve role/persons/profile/assigned workers.
 from replay import mapping_update
 import copy
 q={'facilities':[{'id':'SHOP','role':'SHOP'},{'id':'SHOP2','role':'SHOP'},{'id':'SCHOOL','role':'SCHOOL'}],'episodes':[{'cohort_id':'c','role':'SHOP','persons':10,'facility_id':'SHOP'}]}
 r={'hub_id':'h','cohort_id':'c','from_facility':'SHOP','facility_id':'SHOP2','role':'SHOP','persons':10,'profile_counts':[9,1]}
 sc=dict(stepfree_pct=10);z=copy.deepcopy(q);mapping_update(z,'h',[r],sc);assert z['episodes'][0]['facility_id']=='SHOP2' and z['episodes'][0]['persons']==10
 for mod in [{'facility_id':'SCHOOL'},{'persons':9},{'profile_counts':[10,0]},{'from_facility':'SHOP2'}]:
  try: mapping_update(copy.deepcopy(q),'h',[dict(r,**mod)],sc)
  except AssertionError:pass
  else:raise AssertionError(mod)
 q['episodes'][0]['staff']=True
 try:mapping_update(q,'h',[r],sc)
 except AssertionError:pass
 else:raise AssertionError('staff reassignment')
 result['cases']+=['same role mapped without changing count','cross-role mapping rejected','changed count rejected','changed profile rejected','wrong source rejected','staff reassignment rejected']
 (P/'negative-tests.json').write_text(json.dumps(result,indent=2)+'\n')
 c=city();c['nodes'].append({'id':'C'})
 c['edges'].extend([{'id':'ac','a':'A','b':'C','length_km':.1,'grade':0,'modes':['walk'],'persons_h':{'walk':720}},{'id':'cb','a':'C','b':'B','length_km':.1,'grade':0,'modes':['walk'],'persons_h':{'walk':720}}])
 u=simulate_tours(c,base);z=simulate_tours(c,dict(base,historic_edge_penalty_ticks={'ab':360}))
 def forward(x):return next(r for r in x['routes'] if r['origin']=='A' and r['destination']=='B')
 a,b=forward(u),forward(z);assert [p[0] for p in a['edges']]==['ab'] and [p[0] for p in b['edges']]==['ac','cb']
 assert b['free_ticks']==2*a['free_ticks'] and sum(p[1] for p in b['edges'])==b['free_ticks']
 result['cases'].append('historical route cost can change path, never physical movement duration')
 (P/'negative-tests.json').write_text(json.dumps(result,indent=2)+'\n')
