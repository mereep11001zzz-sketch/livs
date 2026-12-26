from pathlib import Path
import json,hashlib,collections,math,copy
P=Path(__file__).resolve().parent.parent
U='w126-utilities/utility-scenarios.json'
u=json.load(open(P/U));dt=u['slot_min']/60
checks=0;rows=[];maxres=collections.defaultdict(float)
def chk(a,b,key,eps=1e-7):
 global checks
 checks+=1;maxres[key]=max(maxres[key],abs(a-b))
 assert abs(a-b)<=eps*(max(1,abs(a),abs(b))), (key,a,b)
def openat(w,t):return any(a<=t<b for a,b in w)
def check_hub(h,scenario,network):
 loads={r['id']:r for r in network['loads']};seg={r['id']:r for r in network['segments']}
 prev=h['water_initial_l'];power_total=in_total=delivery_total=loss_total=0
 for k,s in enumerate(h['slots']):
  t=s['start_min'];assert t==k*u['slot_min'] and s['end_min']==t+u['slot_min']
  enabled=set(s['enabled_ids']);assert len(enabled)==len(s['enabled_ids'])
  p=collections.defaultdict(float);w=collections.defaultdict(float);ep=el=pu=wd=wl=0.
  for i in enabled:
   l=loads[i];assert l['route_valid'] and openat(l['opening_min'],t)
   if l['kind']=='lift':assert {'TERMINAL:'+n for n in l.get('terminal_node_ids',[l['node_id'],l['other_node_id']])}<=enabled
   if scenario=='trunk-isolation' and 540<=t<900:assert all(h['isolated_trunk_id'] not in q['segment_ids'] for q in l['routes'])
   length=sum(z['path_length_m'] for z in l['routes'])/len(l['routes'])
   hhead=10+sum(seg[x]['uphill_m'] for z in l['routes'] for x in z['segment_ids'])/len(l['routes'])
   take=l['water_l_h']*dt; wf=take*(1+.01*length/1000);pump=wf*9.81*hhead/(.65*3600000*dt);loss=(l['kw']+pump)*.005*length/1000
   ep+=l['kw'];el+=loss;pu+=pump;wd+=take;wl+=wf-take
   for z in l['routes']:
    for k0 in z['segment_ids']:p[k0]+=(l['kw']+pump+loss)/len(l['routes']);w[k0]+=wf/dt/len(l['routes'])
  for key,val in [('equipment_power_kw',ep),('power_loss_kw',el),('pumping_kw',pu),('power_source_draw_kw',ep+el+pu),('water_delivered_l',wd),('water_loss_l',wl)]:chk(val,s[key],key)
  assert s['power_source_draw_kw']<=s['power_source_capacity_kw']+1e-6
  assert s['water_source_in_l']<=s['water_source_capacity_l_h']*dt+1e-6
  for z in set(p)|set(s['branch_power_kw']):
   chk(p[z],s['branch_power_kw'].get(z,0),'branch_power');assert p[z]<=seg[z]['electrical_capacity_kw']+1e-6
  for z in set(w)|set(s['branch_water_l_h']):
   chk(w[z],s['branch_water_l_h'].get(z,0),'branch_water');assert w[z]<=seg[z]['water_capacity_l_h']+1e-6
  prev+=s['water_source_in_l']-wd-wl;chk(prev,s['water_storage_end_l'],'tank_water')
  assert -1e-6<=prev<=h['water_storage_capacity_l']+1e-6
  for group in ('facilities','lifts','terminals'):
   for r in h[group]:
    assert r['actual_utility_verified'] is False
    assert openat(r['utility_windows_min'],t)==(r['facility_id'] in enabled)
  power_total+=s['power_source_draw_kw']*dt;in_total+=s['water_source_in_l'];delivery_total+=wd;loss_total+=wl
 for z,v in [('power_source_kwh',power_total),('water_source_l',in_total),('water_delivered_l',delivery_total),('water_loss_l',loss_total)]:chk(v,h['daily_totals'][z],z)
 chk(prev,h['water_final_l'],'tank_final')
 return {'hub_id':h['hub_id'],'scenario':scenario,'power_source_kwh':power_total,'water_delivered_l':delivery_total,'water_loss_l':loss_total,'slots':len(h['slots'])}
for s in u['scenarios']:
 for h in s['hubs']:rows.append(check_hub(h,s['scenario_id'],u['network'][h['hub_id']]))
# Negative mutations: capacity overrun, conservation break, fake enabled gate
base=u['scenarios'][0]['hubs'][0];bad=[]
for label in ['source_over_capacity','water_appears','unverified_supply_flag','gate_window_mismatch']:
 h=copy.deepcopy(base)
 if label=='source_over_capacity':h['slots'][40]['power_source_draw_kw']+=10000
 if label=='water_appears':h['slots'][1]['water_storage_end_l']+=100
 if label=='unverified_supply_flag':h['facilities'][0]['actual_utility_verified']=True
 if label=='gate_window_mismatch':h['facilities'][0]['utility_windows_min']=[[0,1440]]
 try:check_hub(h,u['scenarios'][0]['scenario_id'],u['network'][h['hub_id']]);ok=False
 except AssertionError:ok=True
 bad.append({'case':label,'rejected':ok})
assert all(x['rejected'] for x in bad)
# Mutations above deliberately increase max errors; report actual replay separately.
checks=0;maxres.clear();rows=[]
for s in u['scenarios']:
 for h in s['hubs']:rows.append(check_hub(h,s['scenario_id'],u['network'][h['hub_id']]))
o={'scope':'Independent arithmetic recomputation of conditional supply tree load, branch limits, enabled facility windows and tank conservation from source design coefficients. No actual hydraulic/electrical network certification. Source water pumping/extraction, physical electrical losses, pressure and storage hardware unverified; design proxy only.','source_sha256':{U:hashlib.sha256((P/U).read_bytes()).hexdigest()},'checked_comparisons':checks,'max_abs_residuals':dict(maxres),'negative_controls':bad,'rows':rows}
(P/'w126-root/utility-ledger-audit.json').write_text(json.dumps(o,indent=2)+'\n')
print(checks,len(rows),dict(maxres),bad)
