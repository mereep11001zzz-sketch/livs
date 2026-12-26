import json,math,hashlib,builtins,sys
from pathlib import Path
from collections import Counter
P=Path('w128-utility')
B=json.load(open('w127-utility/flow-expanded/utility-scenarios.json'))
def check(path):
 D=json.load(path.open()); count=0; maxerr=0
 def ck(c,label):
  nonlocal count
  count+=1
  if not c:raise AssertionError((path,label))
 def eq(a,b,label):
  nonlocal maxerr
  maxerr=max(maxerr,abs(a-b));ck(abs(a-b)<1e-7,label)
 for h,n in D['network'].items():
  b=B['network'][h]
  for key in ['power_source_capacity_kw','water_storage_capacity_l','water_initial_l','water_supply_capacity_l_h','segments']:
   ck(n[key]==b[key],(h,key))
  ck(n['loads']==b['loads'],'exact loads and windows')
  for l,old in zip(n['loads'],b['loads']):
   ck(l['id']==old['id'] and l['routes']==old['routes'] and l['water_l_h']==old['water_l_h'],'fixed utility connections')
 for s in D['scenarios']:
  for row in s['hubs']:
   n=D['network'][row['hub_id']]; ls={x['id']:x for x in n['loads']};ss={x['id']:x for x in n['segments']};store=row['water_initial_l'];prev=store; sumkwh=0
   for i,t in enumerate(row['slots']):
    enabled=set(t['enabled_ids']);ck(len(enabled)==len(t['enabled_ids']),'duplicate id')
    # independently reconstruct conserved resource ledgers from exact enabled loads:
    E=0.;pump=0.;loss=0.;water=0.;wl=0.;pflows=Counter();wflows=Counter()
    for id in enabled:
      l=ls[id];ck(any(a<=i*15<b for a,b in l['opening_min']),'outside open')
      if l['kind']=='lift':ck(all('TERMINAL:'+x in enabled for x in l['terminal_node_ids']),'terminal dependence')
      paths=l['routes'];k=len(paths);distance=sum(p['path_length_m'] for p in paths)/k/1000
      height=10+sum(ss[e]['uphill_m'] for p in paths for e in p['segment_ids'])/k
      demand=l['water_l_h']*.25;lw=demand*.01*distance
      pp=(demand+lw)*9.81*height/(.65*900000)
      lp=(l['kw']+pp)*.005*distance
      E+=l['kw'];pump+=pp;loss+=lp;water+=demand;wl+=lw
      for p in paths:
        for e in p['segment_ids']:
          pflows[e]+=(l['kw']+pp+lp)/k
          wflows[e]+=(demand+lw)*4/k
    eq(t['equipment_power_kw'],E,'equipment')
    eq(t['power_source_draw_kw'],E+pump+loss,'total electric')
    eq(t['pumping_kw'],pump,'pump')
    eq(t['power_loss_kw'],loss,'loss')
    eq(t['water_delivered_l'],water,'water delivery')
    eq(t['water_loss_l'],wl,'water losses')
    ck(t['power_source_draw_kw']<=t['power_source_capacity_kw']+1e-7,'source cap')
    ck(0<=t['water_source_in_l']<=t['water_source_capacity_l_h']*.25+1e-7,'source water')
    store+=t['water_source_in_l']-water-wl
    eq(t['water_storage_end_l'],store,'storage conservation')
    ck(-1e-7<=store<=row['water_storage_capacity_l']+1e-7,'storage limits')
    for f,g,cap in [(pflows,t['branch_power_kw'],'electrical_capacity_kw'),(wflows,t['branch_water_l_h'],'water_capacity_l_h')]:
      ck(set(f)==set(g),'segment set')
      for e,v in f.items():
        eq(v,g[e],'branch ledger')
        ck(0<=v<=ss[e][cap]+1e-7,'branch cap')
    for typ in ['facilities','lifts','terminals']:
     for r in row[typ]:ck((r['facility_id'] in enabled)==any(a<=i*15<b for a,b in r['utility_windows_min']),'gate mismatch')
    sid=s['scenario_id'];minute=i*15
    pc=n['power_source_capacity_kw'];wc=n['water_supply_capacity_l_h']
    if sid=='constrained':pc*=.45;wc*=.4
    if sid=='power-source-outage' and 540<=minute<720:pc=0
    if sid=='water-source-outage' and 480<=minute<1020:wc=0
    if sid=='unknown':pc=wc=0
    eq(t['power_source_capacity_kw'],pc,'source schedule electric')
    eq(t['water_source_capacity_l_h'],wc,'source schedule water')
    if D.get('clinic_future_reserve_enabled'):
     reserve=0
     if sid=='water-source-outage' and wc==0 and pc>0:
      for l in ls.values():
       if l['role']!='CLINIC' or not l['route_valid']:continue
       k=len(l['routes']);km=sum(p['path_length_m'] for p in l['routes'])/k/1000
       duration=sum(max(0,b-max(a,minute+15)) for a,b in l['opening_min'])
       reserve+=duration/60*l['water_l_h']*(1+km*.01)
     eq(t['clinic_future_reserve_target_l'],reserve,'future clinic water target')
     if reserve and any(ls[id]['role']!='CLINIC' and ls[id]['water_l_h']>0 for id in enabled):ck(store>=reserve-1e-7,'reserve retained after other use')
     if sid=='water-source-outage' and wc==0 and pc>0:
      ck(all(id in enabled for id,l in ls.items() if l['role']=='CLINIC' and l['route_valid'] and any(a<=minute<b for a,b in l['opening_min'])),'clinic continuity')
    if sid=='unknown':ck(not enabled,'unknown closed')
    if s['scenario_id']=='power-source-outage' and 540<=i*15<720:ck(not enabled,'outage closed')
    if s['scenario_id']=='trunk-isolation' and 540<=i*15<900:
      ck(all(row['isolated_trunk_id'] not in p['segment_ids'] for e in enabled for p in ls[e]['routes']),'isolated trunk closed')
    sumkwh+=(E+pump+loss)*.25
   eq(store,row['water_final_l'],'daily water')
   eq(sumkwh,row['daily_totals']['power_source_kwh'],'daily electric')
 return dict(checks=count,max_abs_numeric_ledger_residual=maxerr,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
if __name__=='__main__':
 out={}
 for p in sorted(P.glob('*/utility-scenarios.json')):
  out[p.parent.name]=check(p)
 (P/'audit.json').write_text(json.dumps(out,indent=2));print(out)
