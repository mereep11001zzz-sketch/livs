from pathlib import Path
import json
D=Path(__file__).resolve().parent
results=[]
def ck(n,c,**v):
 assert c,n
 results.append(dict(name=n,passed=True,**v))
# Timetable is synthetic; not actual WORLD85 route service.
def path_possible(legs,authorized,depart=8*60):
 t=depart
 for leg in legs:
  if not leg['operating']:return 'cancelled'
  if not leg['facility']:return 'facility pending'
  if leg['border'] and not authorized:return 'permission pending'
  if leg['remaining']<=0:return 'full'
  if t>leg['depart']:return 'connection missed'
  t=leg['arrive']+leg['transfer']
 return t-legs[-1]['transfer']
base=[dict(mode='road',depart=480,arrive=510,transfer=15,facility=True,border=False,remaining=6,operating=True),dict(mode='ship',depart=540,arrive=660,transfer=20,facility=True,border=True,remaining=2,operating=True),dict(mode='rail',depart=690,arrive=730,transfer=0,facility=True,border=False,remaining=4,operating=True)]
def alter(i,**v):return [dict(x,**(v if j==i else {})) for j,x in enumerate(base)]
ck('door to door arrival',path_possible(base,True)==730,minutes=730-480)
ck('permission separate',path_possible(base,False)=='permission pending')
ck('cancelled ship',path_possible(alter(1,operating=False),True)=='cancelled')
ck('unbuilt port cannot serve',path_possible(alter(1,facility=False),True)=='facility pending')
ck('capacity blocked',path_possible(alter(1,remaining=0),True)=='full')
ck('connection missed after delay',path_possible(alter(0,arrive=530),True)=='connection missed')
ck('next offered sailing alternative',path_possible([base[0],dict(base[1],depart=570,arrive=690),dict(base[2],depart=720,arrive=760)],True)==760)
reservations={};free=2
def reserve(tid,quantity):
 global free
 if tid in reservations:return 'duplicate' if reservations[tid]==quantity else 'conflict'
 if quantity<=0 or quantity>free:return 'capacity'
 free-=quantity;reservations[tid]=quantity;return 'reserved'
ck('reserve actual remaining capacity',reserve('A',2)=='reserved' and free==0)
ck('duplicate reservation not double spend',reserve('A',2)=='duplicate' and free==0)
ck('changed intent rejected',reserve('A',1)=='conflict')
ck('concurrent capacity prevents oversell',reserve('B',1)=='capacity')
# Concrete goods on existing vehicle stays same lot.
cargo={'LOT1':{'location':'origin','quantity':40}}
def transport(q,ready):
 if not ready:return 'pending'
 if cargo['LOT1']['location']!='origin' or q!=cargo['LOT1']['quantity']:return 'invalid'
 cargo['LOT1']['location']='destination';return 'delivered'
ck('no shipment before actual trip',transport(40,False)=='pending' and cargo['LOT1']['location']=='origin')
ck('delivery preserves lot identity and stock',transport(40,True)=='delivered' and cargo['LOT1']['quantity']==40)
ck('duplicate delivery denied',transport(40,True)=='invalid')
(D/'itinerary-fixture-results.json').write_text(json.dumps({'passed':len(results),'failed':0,'status':'synthetic, not operational timetable or game','results':results},ensure_ascii=False,indent=2)+'\n')
print('PASS',len(results))
