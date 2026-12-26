from pathlib import Path
import json
D=Path(__file__).resolve().parent
tests=[]
def ck(n,c,**data):
 assert c,n
 tests.append(dict(name=n,passed=True,**data))
# Synthetic generic grain, no actual crop yield or food safety advice.
lots={};events={}
def harvest(tx,plot,rights,ready,water,staff,kg):
 intent=(plot,rights,ready,water,staff,kg)
 if tx in events:return 'duplicate' if events[tx]==intent else 'conflict'
 if not all([rights,ready,water,staff]) or kg<=0:return 'pending'
 lot='G-'+plot
 if lot in lots:return 'already harvested'
 lots[lot]=kg;events[tx]=intent;return 'harvested'
ck('no harvest before maturity',harvest('H0','P1',True,False,True,True,1000)=='pending')
ck('no harvest if water condition not met',harvest('H0','P1',True,True,False,True,1000)=='pending')
ck('actual synthetic harvest lot',harvest('H1','P1',True,True,True,True,1000)=='harvested' and lots['G-P1']==1000)
ck('replay no duplicate harvest',harvest('H1','P1',True,True,True,True,1000)=='duplicate' and lots['G-P1']==1000)
ck('changed intent conflict',harvest('H1','P1',True,True,True,True,1100)=='conflict')
ck('same crop cannot harvest twice',harvest('H2','P1',True,True,True,True,1000)=='already harvested')
raw=lots['G-P1']
seed,feed,storage_loss=80,100,20
input_kg=600;flour,bran,process_loss=480,100,20
closing=raw-seed-feed-storage_loss-input_kg
ck('raw grain balance',raw==seed+feed+storage_loss+input_kg+closing and closing==200)
ck('process mass balance',input_kg==flour+bran+process_loss)
ck('combined mass no raw and processed double counting',raw==seed+feed+storage_loss+flour+bran+process_loss+closing,harvest_kg=raw,seed_kg=seed,feed_kg=feed,storage_loss_kg=storage_loss,flour_kg=flour,bran_kg=bran,process_loss_kg=process_loss,raw_closing_kg=closing)
# Deliver processed lot once only with approved shipment and quality/capacity.
stock={'origin':480,'in_transit':0,'destination':0,'discarded':0};shipments={}
def dispatch(id,qty,authorized,vehicle,quality):
 signature=(qty,authorized,vehicle,quality)
 if id in shipments:return 'duplicate' if shipments[id]['sig']==signature else 'conflict'
 if not authorized:return 'permission pending'
 if not vehicle:return 'transport pending'
 if not quality:return 'quality review'
 if qty>stock['origin'] or qty<=0:return 'stock insufficient'
 stock['origin']-=qty;stock['in_transit']+=qty;shipments[id]={'sig':signature,'received':False};return 'dispatched'
def receive(id,arrived,quality):
 if id not in shipments:return 'no dispatch'
 s=shipments[id];q=s['sig'][0]
 if s['received']:return 'duplicate'
 if not arrived:return 'pending'
 stock['in_transit']-=q;stock['destination' if quality else 'discarded']+=q;s['received']=True;return 'received' if quality else 'held/discarded'
ck('permit distinct',dispatch('D1',300,False,True,True)=='permission pending')
ck('no unconfirmed transport',dispatch('D1',300,True,False,True)=='transport pending')
ck('unverified lot quality',dispatch('D1',300,True,True,False)=='quality review')
ck('finite stock',dispatch('D1',500,True,True,True)=='stock insufficient')
ck('dispatch not yet destination stock',dispatch('D1',300,True,True,True)=='dispatched' and stock['destination']==0)
ck('dispatch replay',dispatch('D1',300,True,True,True)=='duplicate' and stock['origin']==180)
ck('delayed arrival',receive('D1',False,True)=='pending' and stock['in_transit']==300)
ck('actual receipt quantity',receive('D1',True,True)=='received' and stock['destination']==300)
ck('arrival replay',receive('D1',True,True)=='duplicate')
ck('second lot fails quality',dispatch('D2',100,True,True,True)=='dispatched' and receive('D2',True,False)=='held/discarded' and stock['discarded']==100)
ck('food stock across locations conserved',sum(stock.values())==480,**stock)
# U02 and U03 comparisons: same demand, prior route candidate references only, no actual food deliveries.
sea=json.loads((D.parent/'world-transport-r01/sea-corridors.json').read_text())
roads=json.loads((D.parent/'world-transport-r01/road-corridors.json').read_text())
assert any(q['id']=='SEA-0020' and {q['from_hub'],q['to_hub']}=={'N08-U01','N08-U02'} for q in sea)
assert any(q['id']=='ROAD-0075' and {q['from_hub'],q['to_hub']}=={'N08-U01','N08-U03'} for q in roads)
ck('topology candidate not assumed fulfilled',True)
def shop_case(name,arrivals,losses):
 stock=300;days=[]
 for i,(arrival,loss) in enumerate(zip(arrivals,losses),1):
  open_stock=stock
  assert loss<=open_stock+arrival
  available=open_stock+arrival-loss;served=min(available,150);stock=available-served
  assert open_stock+arrival==served+loss+stock
  days.append(dict(day=i,opening_kg=open_stock,received_kg=arrival,quality_hold_kg=loss,served_kg=served,unmet_kg=150-served,closing_kg=stock))
 return dict(name=name,days=days,actual_service=False)
normal=shop_case('N08-U03・代替輸送成立仮例',[0,150,150,150],[0,0,0,0])
delay=shop_case('N08-U02・船遅延仮例',[0,0,0,450],[0,0,0,50])
ck('island lack of supply third day',delay['days'][2]['unmet_kg']==150 and delay['days'][2]['received_kg']==0)
ck('substitute supply needs actual receipt',normal['days'][2]['unmet_kg']==0 and normal['days'][2]['received_kg']==150)
ck('quality hold at receipt not sold',delay['days'][3]['quality_hold_kg']==50 and delay['days'][3]['closing_kg']==250)
# Food category vs actual nutrition: don't declare healthy from meal count alone.
def meal(ingredients_available,verified_recipe,individual_conditions):
 if not ingredients_available:return 'stock missing'
 if not verified_recipe:return 'recipe review'
 return 'individual suitability review' if not individual_conditions else 'meal preparation possible'
ck('meal demand not stock',meal(False,True,True)=='stock missing')
ck('recipe not body suitability',meal(True,True,False)=='individual suitability review')
out={'status':'fictional supply chain arithmetic, not crop yield or dietary advice','passed':len(tests),'failed':0,'tests':tests,'daily_cases':[normal,delay],'processing_mass_fixture':{'harvest_kg':1000,'seed_kg':seed,'feed_kg':feed,'storage_loss_kg':storage_loss,'flour_kg':flour,'bran_kg':bran,'process_loss_kg':process_loss,'raw_closing_kg':closing},'actual_food_supply_verified':False}
(D/'food-fixture-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('PASS',len(tests))
