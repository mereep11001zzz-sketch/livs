import json, math,hashlib
from pathlib import Path
p=Path('w126-utilities');d=json.load(open(p/'utility-scenarios.json')); eps=1e-7
checks=0
def ck(x,msg):
 global checks
 checks+=1
 if not x:raise AssertionError(msg)
for h,n in d['network'].items():
 for l in n['loads']:
  ck(l['route_valid'],(h,l['id'],'route')); ss={x['id']:x for x in n['segments']}
  for r in l['routes']:
   cur=n['source_node']
   for k in r['segment_ids']:
    z=ss[k];ck(z['from_node']==cur,(h,k,'continuity'));cur=z['to_node']
    ck(abs(math.dist(*z['points_xyz_m'])-z['length_m'])<eps,(h,k,'length'))
   ck(cur==r['endpoint'],(h,l['id'],'endpoint'))
summary=[]
for s in d['scenarios']:
 for h in s['hubs']:
  hid=h['hub_id'];N=d['network'][hid];ss={x['id']:x for x in N['segments']};L={x['id']:x for x in N['loads']}
  prev=h['water_initial_l'];tot_in=tot_out=tot_loss=0.
  for i,x in enumerate(h['slots']):
   ck(x['start_min']==15*i and x['end_min']==15*(i+1),'slot continuity')
   ck(-eps<=x['power_source_draw_kw']<=x['power_source_capacity_kw']+eps,'source power')
   ck(-eps<=x['water_source_in_l']<=.25*x['water_source_capacity_l_h']+eps,'source water')
   ck(abs(x['power_source_draw_kw']-x['equipment_power_kw']-x['power_loss_kw']-x['pumping_kw'])<eps,'electric balance')
   ck(abs(prev+x['water_source_in_l']-x['water_delivered_l']-x['water_loss_l']-x['water_storage_end_l'])<eps,'water balance')
   ck(-eps<=x['water_storage_end_l']<=h['water_storage_capacity_l']+eps,'storage capacity')
   prev=x['water_storage_end_l'];tot_in+=x['water_source_in_l'];tot_out+=x['water_delivered_l'];tot_loss+=x['water_loss_l']
   ids=set(x['enabled_ids'])
   ck(len(ids)==len(x['enabled_ids']),'unique enabled')
   for k,v in x['branch_power_kw'].items():ck(-eps<=v<=ss[k]['electrical_capacity_kw']+eps,'branch power limit')
   for k,v in x['branch_water_l_h'].items():ck(-eps<=v<=ss[k]['water_capacity_l_h']+eps,'branch water limit')
   for lid in ids:
    l=L[lid]; ck(any(a<=15*i<b for a,b in l['opening_min']),'opening')
    if l['kind']=='lift': ck(all('TERMINAL:'+n in ids for n in l['terminal_node_ids']),'terminal dependency')
   for group in ['facilities','lifts','terminals']:
    for r in h[group]:
     ck((r['facility_id'] in ids)==any(a<=15*i<b for a,b in r['utility_windows_min']),'window mismatch')
   if s['scenario_id']=='unknown':ck(not ids,'unknown must closed')
  ck(abs(h['water_initial_l']+tot_in-tot_out-tot_loss-h['water_final_l'])<eps,'daily conservation')
  if s['scenario_id']=='normal':
   for g in ['facilities','lifts','terminals']:
    for l in h[g]:ck(l['opening_min']==l['utility_windows_min'],'normal not full window')
  summary.append(dict(scenario=s['scenario_id'],hub_id=hid,facility_minutes=sum(sum(b-a for a,b in f['utility_windows_min']) for f in h['facilities']),lift_minutes=sum(sum(b-a for a,b in f['utility_windows_min']) for f in h['lifts']),water_l_day=tot_out,source_electric_kwh=h['daily_totals']['power_source_kwh'],water_store_end_l=h['water_final_l']))
out=dict(checks=checks,pass_=True,source_sha256=hashlib.sha256((p/'utility-scenarios.json').read_bytes()).hexdigest(),summary=summary)
(p/'audit.json').write_text(json.dumps(out,indent=2))
print(checks,'checks pass')
