from pathlib import Path
import json,math
D=Path(__file__).resolve().parent
tests=[]
def ck(n,c,**d):
 assert c,n
 tests.append(dict(name=n,passed=True,**d))
# Entirely synthetic 3 equal-population zones; one-world-day energy units kWh, water L.
defs={'A':{'label':'千凪・仮都市','population':1000,'power_need':3500,'water_need':120000,'source_max':160000,'eco_reserve':10000,'plant_max':150000,'pipe_max':140000,'quality':True,'waste_capacity':100000,'holding':30000,'data_need':300,'data_capacity':350,'load':{'clinic':300,'water':800,'telecom':200,'waste':300,'other':1900}},
'B':{'label':'北凪・仮都市','population':1000,'power_need':3500,'water_need':120000,'source_max':160000,'eco_reserve':10000,'plant_max':150000,'pipe_max':140000,'quality':True,'waste_capacity':100000,'holding':30000,'data_need':300,'data_capacity':350,'load':{'clinic':300,'water':800,'telecom':200,'waste':300,'other':1900}},
'C':{'label':'離島・仮地域','population':1000,'power_need':2000,'water_need':80000,'source_max':110000,'eco_reserve':10000,'plant_max':100000,'pipe_max':100000,'quality':True,'waste_capacity':80000,'holding':30000,'data_need':200,'data_capacity':200,'load':{'clinic':200,'water':600,'telecom':100,'waste':200,'other':900}}}
def services(k,power,quality=None,source_max=None,backhaul=True):
 z=defs[k];left=power;alloc={}
 for n,need in z['load'].items():
  alloc[n]=min(left,need);left-=alloc[n]
 assert left==0
 safe=z['quality'] if quality is None else quality
 resource=z['source_max'] if source_max is None else source_max
 raw=min(max(0,resource-z['eco_reserve']),z['plant_max'],alloc['water']*200) if safe else 0
 treatment_loss=raw//10;treated=raw-treatment_loss
 pipe=min(treated,z['pipe_max']);pipe_loss=pipe//20
 available=pipe-pipe_loss;used=min(available,z['water_need'])
 reserve=treated-pipe+available-used
 waste=used*8//10
 waste_treated=min(waste,z['waste_capacity'],alloc['waste']*400)
 hold=min(waste-waste_treated,z['holding']);unmanaged=waste-waste_treated-hold
 data=min(z['data_need'],z['data_capacity'],z['data_need']*alloc['telecom']//z['load']['telecom']) if backhaul else 0
 assert raw==treatment_loss+pipe_loss+used+reserve
 assert waste==waste_treated+hold+unmanaged
 return dict(power_delivered=power,power_unmet=z['power_need']-power,power_allocated=alloc,water_raw_withdrawal=raw,treatment_loss=treatment_loss,pipe_loss=pipe_loss,water_used=used,water_unmet=z['water_need']-used,water_reserve=reserve,waste_generated=waste,waste_treated=waste_treated,waste_held=hold,waste_unmanaged_alert=unmanaged,simultaneous_connections_possible=data,connection_unmet=z['data_need']-data)
def scenario(label,a_supply,b_supply,c_supply,link_cap,backhaul=True,water_quality=True,source_max=None):
 # Fixed single feeder A -> B; no sharing without connected path, no new electricity. Capacity & loss are synthetic.
 a_given=min(a_supply,defs['A']['power_need']);b_local=min(b_supply,defs['B']['power_need']);c_given=min(c_supply,defs['C']['power_need'])
 requested=max(0,defs['B']['power_need']-b_local)
 sent=min(max(0,a_supply-a_given),link_cap,math.ceil(requested*10/9))
 received=sent*9//10;loss=sent-received
 a_unused=a_supply-a_given-sent;b_unused=b_supply-b_local;c_unused=c_supply-c_given
 served={'A':services('A',a_given),'B':services('B',b_local+received,quality=water_quality,source_max=source_max,backhaul=backhaul),'C':services('C',c_given)}
 total=sum(v['power_delivered'] for v in served.values());unused=a_unused+b_unused+c_unused
 assert a_supply+b_supply+c_supply==total+loss+unused
 return dict(label=label,available_generation=a_supply+b_supply+c_supply,electricity_consumed=total,link_sent=sent,link_received=received,link_loss=loss,unused_generation_capacity=unused,zones=served,actual_service=False)
normal=scenario('正常（仮）',8000,600,2000,3400)
outage=scenario('広域供給停止（仮）',2300,600,2000,0)
limited=scenario('一部復旧（仮）',6500,600,2000,1200)
ck('normal urban and island energy',all(normal['zones'][k]['power_unmet']==0 for k in defs))
ck('normal full water service',all(normal['zones'][k]['water_unmet']==0 for k in defs))
ck('outage feeder zero',outage['link_sent']==outage['link_received']==0)
ck('B local fallback constrained',outage['zones']['B']['power_delivered']==600 and outage['zones']['B']['power_unmet']==2900)
ck('essential allocation not all use restored',outage['zones']['B']['power_allocated']['clinic']==300 and outage['zones']['B']['power_allocated']['water']==300 and outage['zones']['B']['power_allocated']['other']==0)
ck('power outage affects water',outage['zones']['B']['water_used']==51300 and outage['zones']['B']['water_unmet']==68700)
ck('waste held and hazard unresolved',outage['zones']['B']['waste_held']==30000 and outage['zones']['B']['waste_unmanaged_alert']==11040)
ck('telecom needs power',outage['zones']['B']['simultaneous_connections_possible']==0)
ck('island independent source unchanged',outage['zones']['C']==normal['zones']['C'])
ck('partial restoration not automatic full',limited['zones']['B']['power_delivered']==1680 and limited['zones']['B']['power_unmet']==1820 and limited['link_loss']==120)
q=scenario('水質未確認',8000,600,2000,3400,water_quality=False)
ck('unverified water no safe delivery',q['zones']['B']['water_used']==0 and q['zones']['B']['water_raw_withdrawal']==0)
q2=scenario('水源渇水',8000,600,2000,3400,source_max=60000)
ck('ecological reserve respected',q2['zones']['B']['water_raw_withdrawal']==50000 and q2['zones']['B']['water_used']==42750)
q3=scenario('通信幹線停止',8000,600,2000,3400,backhaul=False)
ck('electricity not equal internet',q3['zones']['B']['power_unmet']==0 and q3['zones']['B']['simultaneous_connections_possible']==0)
# Metering actual delivered/consumed units only, no double bill; tariff is fixture not market price.
meter={};cash=10000
def settle(tx,actual_kwh,unit_price,consented):
 global cash
 sig=(actual_kwh,unit_price,consented)
 if tx in meter:return 'duplicate' if meter[tx]==sig else 'conflict'
 if not consented:return 'contract pending'
 cost=actual_kwh*unit_price
 if cost>cash:return 'unpaid obligation'
 cash-=cost;meter[tx]=sig;return 'paid'
ck('bill actual usage only',settle('M1',600,2,True)=='paid' and cash==8800)
ck('meter replay',settle('M1',600,2,True)=='duplicate' and cash==8800)
ck('meter changed intent refused',settle('M1',700,2,True)=='conflict')
ck('payment shortage explicit',settle('M2',10000,2,True)=='unpaid obligation' and cash==8800)
# Repair cannot mark a feeder restored without approved task, qualified worker, part, access, elapsed time.
def repair(approved,worker,part,access,done):
 return 'restore candidate' if all([approved,worker,part,access,done]) else 'pending'
for args in [(False,True,True,True,True),(True,False,True,True,True),(True,True,False,True,True),(True,True,True,False,True),(True,True,True,True,False)]:
 ck('repair pending missing condition '+str(args.index(False)),repair(*args)=='pending')
ck('repair completion permits service check',repair(True,True,True,True,True)=='restore candidate')
# Actual WORLD85 candidate topology, entirely synthetic local provisioning.
roads=json.loads((D.parent/'world-transport-r01/road-corridors.json').read_text())
seas=json.loads((D.parent/'world-transport-r01/sea-corridors.json').read_text())
airs=json.loads((D.parent/'world-transport-r01/air-link-candidates.json').read_text())
term='N08-U02'
local_ferries=[r for r in seas if term in [r['from_hub'],r['to_hub']] and r['from_country']==r['to_country']=='N08']
ck('Minashiro candidate only one listed domestic ferry link',len(local_ferries)==1 and local_ferries[0]['id']=='SEA-0020' and not any(term in [r['from_hub'],r['to_hub']] for r in roads+airs))
# If ferry dispatch is delayed and grid service is restored, the inventory remains unchanged until confirmed receipt.
reserve=80000;daily=[];receipt_ids=set()
for day,power,cargo in [(1,False,0),(2,True,0),(3,True,0),(4,True,60000)]:
 start=reserve;local=20000 if power else 0
 if cargo:
  assert 'W86-SYNTH-CARGO-01' not in receipt_ids
  receipt_ids.add('W86-SYNTH-CARGO-01')
 used=min(start+local+cargo,50000);reserve=start+local+cargo-used
 daily.append(dict(day=day,power_restored=power,opening_l=start,local_safe_production_l=local,actual_received_l=cargo,delivered_l=used,unmet_l=50000-used,closing_l=reserve))
 assert start+local+cargo==used+reserve
ck('power restored not cargo receipt',daily[1]['power_restored'] and daily[1]['actual_received_l']==0 and daily[1]['closing_l']==0)
ck('delay causes water shortage despite power',daily[2]['delivered_l']==20000 and daily[2]['unmet_l']==30000)
ck('confirmed cargo restores provision without duplicate',daily[3]['actual_received_l']==60000 and daily[3]['delivered_l']==50000 and reserve==30000 and len(receipt_ids)==1)
out={'status':'synthetic aggregate one-day accounting fixtures, not engineering or real infrastructure vulnerability analysis','passed':len(tests),'failed':0,'tests':tests,'scenarios':[normal,outage,limited],'additional':[q,q2,q3],'minashiro_U02_ferry_delay_fixture':daily,'actual_infrastructure_verified':False}
(D/'utility-fixture-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print('PASS',len(tests))
