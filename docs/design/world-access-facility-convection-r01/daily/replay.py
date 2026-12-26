#!/usr/bin/env python3
from pathlib import Path
import json,sys,hashlib,gzip,math,collections,argparse
P=Path(__file__).resolve().parent; BASE=P.parent
sys.path.insert(0,str(BASE/'w123-transport'))
from run import build as old_build # prior module directory intentionally first
from pairsafe import simulate_tours
from profiles import permitted
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,o):Path(p).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
N=BASE/'w123-terrain/pilot-network.json'; D=BASE/'w123-demand/pilot-demand.json'; M=BASE/'w123-common/pilot-manifest.json'
A=BASE/'w123-common/local-service-alternatives.json'; B=BASE/'w123-transport/additional-Hstrict-summary.json'
NS={x['hub_id']:x for x in load(N)['pilots']}; DS={x['hub_id']:x for x in load(D)['pilots']}; MS={x['hub_id']:x for x in load(M)['pilots']}; AA={x['hub_id']:x for x in load(A)['results'] if x['terrain']=='Hstrict'}; BB={x['hub_id']:x for x in load(B)}
def build_city(h):
 n,d,m=NS[h],DS[h],MS[h]; assert n['old_population_urban']==d['native_urban_resident_count']==m['old_anchor_urban']
 c=old_build(n,d,'Hstrict',{})
 c['facilities']=BB[h]['facility_allocations']
 mapping={(q['role'],z):q['additional_candidate_grid_node'] for q in AA[h]['proposed_additional_roles'] for z in q['residential_zones']}
 c['episodes']=[dict(e,facility_id=e['role']+'@'+mapping[e['role'],e['origin_zone']] if (e['role'],e['origin_zone']) in mapping else e['role']) for e in c['episodes']]
 return c
def validate(c,a,sc):
 nodes={x['id']:x for x in c['nodes']}; E={e['id']:e for e in c['edges']}
 count=0
 for r in a['routes']:
  if r['edges'] is None:continue
  k=r['origin']; d=0
  for eid,t in r['edges']:
   e=E[eid]; assert permitted(e,r['profile'],sc) and k in [e['a'],e['b']]
   k=e['a'] if k==e['b'] else e['b'];d+=t;count+=1
  assert k==r['destination'] and d==r['free_ticks']
 return count
def edge_updates(c,h,rows):
 # Normalized source rows produced by adapter; no original edge replacement.
 ids={e['id'] for e in c['edges']}; nodes={n['id'] for n in c['nodes']}
 for row in rows:
  if row['hub_id']!=h:continue
  for n in row.get('nodes',[]):
   if n['id'] not in nodes:c['nodes'].append(n);nodes.add(n['id'])
  for e in row['edges']:
   assert e['id'] not in ids and e['a'] in nodes and e['b'] in nodes and e['a']!=e['b']
   assert e['length_km']>0 and math.isfinite(e['length_km'])
   c['edges'].append(e);ids.add(e['id'])
def facility_updates(c,h,rows,sc):
 if not sc.get('facilities'):return
 rmap={(r['hub_id'],r['facility_id']):r for r in rows}; seen=set()
 for f in c['facilities']:
  key=(h,f['id']);r=rmap.get(key)
  if r:
   seen.add(key)
   # Operational candidate only, min with W123 split budget and no increases.
   fg=max(0,int(r['persons_h'])); assert r['node']==f['node']
   f['persons_h']=min(f['persons_h'],fg)
   if f['concurrent'] is not None:f['concurrent']=min(f['concurrent'],max(0,int(r['concurrent'])))
   if r.get('opening_min') is not None: f['opening_min']=r['opening_min']
 assert all(k in seen for k in rmap if k[0]==h)
def run_case(h,sc,access,fac):
 c=build_city(h)
 if sc.get('stairs') or sc.get('ramps') or sc.get('paths'):edge_updates(c,h,access)
 if sc.get('facilities'):facility_updates(c,h,fac,sc)
 a=simulate_tours(c,sc)
 assert a['totals']['requested_tours']==BB[h]['totals']['requested_tours']
 a.update(hub_id=h,terrain='Hstrict',scenario=sc['name'],parameters=sc,population_urban=MS[h]['old_anchor_urban'],validated_edge_visits=validate(c,a,sc))
 # Explicit facility-zero attribution, no claim about actual building opening.
 zero={f['id'] for f in c['facilities'] if f['persons_h']==0 or f['concurrent']==0}
 a['closed_candidate_facilities']=sorted(zero)
 a['requested_to_closed_candidate_facilities']=sum(e['persons'] for e in c['episodes'] if e['facility_id'] in zero)
 a['facility_allocations']=c['facilities']
 return a
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--baseline-only',action='store_true');ap.add_argument('--geometry-only',action='store_true');args=ap.parse_args()
 accessp=P/'access-adapted.json';facp=P/'facilities-adapted.json'
 access=load(accessp)['pilots'] if accessp.exists() else []
 fac=load(facp)['facilities'] if facp.exists() else []
 if not args.baseline_only: assert access and (fac or args.geometry_only),'wait for candidate source adapters'
 base=dict(speed=1,edge_capacity=1,facility_capacity=1,all_walk=True,stepfree_pct=0)
 cases=[dict(base,name='W123_exact_replay')]
 if not args.baseline_only:
  cases += [dict(base,name='profile_only_10pct',stepfree_pct=10),dict(base,name='stairs_10pct',stepfree_pct=10,stairs=True),dict(base,name='ramps_paths_10pct',stepfree_pct=10,ramps=True,paths=True),dict(base,name='all_geometry_10pct',stepfree_pct=10,stairs=True,ramps=True,paths=True),dict(base,name='facility_only',facilities=True),dict(base,name='combined_10pct',stepfree_pct=10,stairs=True,ramps=True,paths=True,facilities=True),dict(base,name='combined_0pct',stairs=True,ramps=True,paths=True,facilities=True),dict(base,name='combined_20pct',stepfree_pct=20,stairs=True,ramps=True,paths=True,facilities=True)]
 if args.geometry_only:cases=[s for s in cases if not s.get('facilities')]
 out=[]
 for sc in cases:
  for h in NS:
   a=run_case(h,sc,access,fac)
   if sc['name']=='W123_exact_replay':
    assert a['totals']==BB[h]['totals'],(h,a['totals'],BB[h]['totals'])
   out.append(a)
   print(sc['name'],h,a['totals']['requested_tours'],a['totals']['home_returned'],a['totals']['out_no_path'],a['totals']['out_facility_queue'],flush=True)
 cats=['requested_tours','home_returned','out_no_path','out_facility_queue','out_admitted','out_edge_queue','out_travel_end','return_no_path','return_edge_queue','return_travel_end','return_gate_queue','activity_end']
 sums={}
 for sc in cases:
  rows=[x for x in out if x['scenario']==sc['name']]
  sums[sc['name']]={k:sum(x['totals'].get(k,0) for x in rows) for k in cats}
  sums[sc['name']]['by_profile']={p:{k:sum(x['by_profile'].get(p,{}).get(k,0) for x in rows) for k in cats} for p in ['ordinary','stepfree']}
 tag='baseline-replay' if args.baseline_only else ('geometry' if args.geometry_only else 'comparison')
 sources=[N,D,M,A,B]+([accessp] if access else [])+([facp] if fac else [])
 raw=(json.dumps({'source_sha256':{str(x.relative_to(BASE)):sha(x) for x in sources},'results':out},ensure_ascii=False,separators=(',',':'))+'\n').encode()
 (P/(tag+'.json.gz')).write_bytes(gzip.compress(raw,mtime=0))
 save(P/(tag+'-summary.json'),dict(scenarios=sums,rows=[{k:x[k] for k in ['hub_id','scenario','totals','by_profile','peak_edge_queue','peak_facility_queue','validated_edge_visits','closed_candidate_facilities','requested_to_closed_candidate_facilities']} for x in out],raw_sha256=hashlib.sha256(raw).hexdigest(),raw_bytes=len(raw),scenario_count=len(cases),population_urban=sum(m['old_anchor_urban'] for m in MS.values())))
if __name__=='__main__':main()
