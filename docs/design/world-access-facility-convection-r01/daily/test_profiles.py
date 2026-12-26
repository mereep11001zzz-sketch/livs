#!/usr/bin/env python3
import sys
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'w123-transport'))
from pairsafe import simulate_tours
import json,copy
def city():
 return {'nodes':[{'id':x} for x in ['A','B','C']],
 'edges':[dict(id='st',a='A',b='B',length_km=.03,grade=.5,modes=['walk'],access_class='stairs',geometry_pass=True,stepfree_pass=False,kmh=2,persons_h={'walk':720}),dict(id='ra',a='A',b='B',length_km=.12,grade=.07,modes=['walk'],access_class='ramp',geometry_pass=True,stepfree_pass=True,kmh=3,persons_h={'walk':360})],
 'facilities':[dict(id='SHOP',node='B',role='SHOP',persons_h=120,concurrent=15,opening_min=[[0,120]])],
 'episodes':[dict(cohort_id='x',origin_zone='A',role='SHOP',persons=20,departure_hour=0,return_departure_hour=1),dict(cohort_id='z',origin_zone='C',role='SHOP',persons=3,departure_hour=0,return_departure_hour=1)]}
sc=dict(speed=1,edge_capacity=1,facility_capacity=1,all_walk=True,stepfree_pct=50)
out={}
for label,update in [('stairs',dict(stairs=True)),('ramps',dict(ramps=True)),('combined',dict(stairs=True,ramps=True)),('closed_gate',dict(stairs=True,ramps=True)),('rejected_ramp',dict(ramps=True))]:
 c=city()
 if label=='closed_gate':c['facilities'][0]['persons_h']=0
 if label=='rejected_ramp':next(e for e in c['edges'] if e['id']=='ra')['geometry_pass']=False
 a=simulate_tours(c,dict(sc,**update),horizon=180)
 assert a['totals']['requested_tours']==23
 assert a['totals']['home_returned']<=a['totals']['out_admitted']
 if label=='stairs':assert a['by_profile']['stepfree']['home_returned']==0 and a['totals']['home_returned']==10
 if label in ['ramps','combined']:assert a['totals']['home_returned']==20 and a['by_profile']['stepfree']['home_returned']==10
 if label=='closed_gate':assert a['totals']['home_returned']==a['totals']['out_admitted']==0
 if label=='rejected_ramp':assert a['totals']['home_returned']==0 and a['totals']['out_no_path']==23
 for r in a['routes']:
  if r['profile']=='stepfree' and r['edges']:assert all(eid!='st' for eid,_ in r['edges'])
 out[label]=a
(P/'profile-negative-tests.json').write_text(json.dumps(out,indent=2)+'\n')
print('verified:', list(out))
