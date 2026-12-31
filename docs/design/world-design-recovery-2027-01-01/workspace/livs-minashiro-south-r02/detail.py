from pathlib import Path
import csv,math,collections as C,json,numpy as np
P=Path(__file__).resolve().parent;B=P.parent;old=B/'livs-eight-sites-minashiro-r01'
def t(p):return list(csv.DictReader(p.open(encoding='utf8'),delimiter='\t'))
def wr(n,r):
 with (P/n).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(r[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(r)
paths=t(old/'local-path-shapes.tsv');regs=t(old/'N08-southern-region-candidates.tsv');supply=t(P/'facility-and-supply-targets.tsv')
routes=[]
for r,food in zip(regs,supply):
 key='N08-'+r['old_component_min'];d={a['route_id'].split(key+'-')[1]:float(a['distance_km']) for a in paths if a['route_id'].startswith(key+'-')}
 # 1x physical movement with projected station feeder, boarding; within current real-time world schedule.
 for mode,v1,v2,v3,wait in [('車＋フェリー',70,35,35,25),('高速鉄道＋フェリー',160,35,35,20),('高速鉄道＋高速船',160,55,35,20)]:
  real=(d['main-feeder']/v1+d['sea']/v2+d['island-feeder']/v3)*60+wait
  routes.append(dict(island=r['island'],mode=mode,main_land_km=d['main-feeder'],sea_mask_km=d['sea'],island_land_km=d['island-feeder'],speed_main_kmh=v1,speed_sea_kmh=v2,speed_local_kmh=v3,wait_transfer_real_min=wait,time_real_min=round(real,1),time_world_hours=round(real*24/185,2),actual_route=False))
 # No additional national food demand; use conservative island cargo design if no local food.
 daily=float(food['food_t_day']);per_voy=50;loads=math.ceil(daily/per_voy)
 food.update(cargo_food_t_per_world_day=daily,food_cargo_50t_trips_per_world_day=loads,food_stock_14d_t=round(daily*14,2),actual_throughput=False)
wr('transport-time-design.tsv',routes);wr('island-cargo-targets.tsv',supply)
# independent path shape check on revised coarse map.
f=np.load(P/'N08-geography-design-r02.npz');z=f['z'].ravel();land=f['land'].ravel();sea=f['sea'].ravel();own=f['territory'].ravel();W=3000;H=1500;R=1250
lat=np.arcsin(1-2*(np.arange(H)+.5)/H);ew=2*R*np.arcsin(np.cos(lat)*np.sin(np.pi/W));ns=R*abs(np.diff(lat))
def step(u,v):
 y,x=divmod(u,W);yy,xx=divmod(v,W)
 assert (y==yy and (abs(x-xx) in (1,W-1))) or (x==xx and abs(y-yy)==1),(u,v)
 return ew[y] if y==yy else ns[min(y,yy)]
summary={}
for name,depth in [('overlay-grade12-paths.tsv',None),('overlay-grade12-sea0-paths.tsv',0),('overlay-grade12-sea30-paths.tsv',30)]:
 groups=C.defaultdict(list)
 for row in t(P/name):groups[row['edge_id']].append(row)
 ct=0
 for edge,rs in groups.items():
  parts=C.defaultdict(list)
  for r in rs:parts[r['segment']].append((int(r['sequence']),int(r['cell_id'])))
  for seg,vals in parts.items():
   vals=[v for _,v in sorted(vals)];ct+=len(vals)
   if seg=='ocean':assert all(sea[v] and -z[v]>=depth for v in vals)
   else:assert all(land[v] for v in vals)
   for u,v in zip(vals,vals[1:]):
    dl=step(u,v)
    if seg!='ocean':assert abs(int(z[u])-int(z[v]))/(dl*1000)<=.1200001
 summary[name]=dict(paths=len(groups),cells=ct)
# N08 domestic original path must remain consistent, including chosen entrances
local=C.defaultdict(list)
for row in t(old/'local-path-cells.tsv'):
 if row['route_id'].startswith('N08-'):local[row['route_id']].append(row)
for key,rows in local.items():
 vals=[int(r['cell_id']) for r in sorted(rows,key=lambda r:int(r['sequence']))];ism=rows[0]['mode']=='sea'
 assert all(sea[v] and -z[v]>=30 if ism else land[v] and own[v]==8 for v in vals)
 for u,v in zip(vals,vals[1:]):
  dl=step(u,v)
  if not ism:assert abs(int(z[u])-int(z[v]))/(dl*1000)<=.1200001
summary['N08_domestic']={'paths':len(local),'cells':sum(map(len,local.values()))}
# contact count unaffected; previous scenario food and candidate edge counts same
a=json.loads((old/'overlay-audit.json').read_text());b=json.loads((P/'overlay-audit.json').read_text());assert a['flow_scenarios']==b['flow_scenarios'];assert b['N08_land_delta_applied']
summary['flow_scenarios_identical']=True
(P/'route-verification.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
print(summary)
