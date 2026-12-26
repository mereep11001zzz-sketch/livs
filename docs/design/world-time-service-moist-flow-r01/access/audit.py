from pathlib import Path
import json,hashlib,math,itertools,collections,numpy as np
P=Path(__file__).resolve().parent.parent
exec(compile((P/'w125-access/fixed-assignment-audit.py').read_text().split('rows=[]')[0],'fixed','exec'))
exec(compile('def cross'+(P/'w125-root/joint-clearance.py').read_text().split('def cross')[1].split('hits=[];pair_count=0')[0],'sat','exec'))
old=src('w125-access/conflict-pruned-network.json')
ref=src('w125-access/compact-network.json')
files=['pruned-1.5.json','station-network.json','unpruned-1.5.json','unpruned-3.0.json']
result=[]
for file in files:
 if not (P/'w126-access'/file).exists():continue
 x=src('w126-access/'+file);inventory={(p['hub_id'],p['terrain']):p for p in (old if x['source_mode']=='pruned' else ref)['pilots']};rows=[]
 for p in x['pilots']:
  h,t=p['hub_id'],p['terrain'];previous=inventory[(h,t)];ids={e['id'] for e in previous['added_edges']};es=p['added_edges']; E={e['id']:e for e in es}; lifts=[e for e in es if e['kind']=='inclined_lift']; nodes={n['id']:n for n in p['new_nodes']}; terminals=p['terminal_nodes'];parts=[];pairs=0
  assert all(e['id'] in ids for e in lifts)
  assert all(e['id'] in E for e in previous['added_edges'] if e['kind']!='inclined_lift')
  for station in terminals:
   for d in station['docks']:
    assert d['dock_node_id'] in nodes and d['lift_edge_id'] in E
    assert d['dock_node_id'] in (E[d['lift_edge_id']]['from'],E[d['lift_edge_id']]['to'])
    assert d['queue_capacity_persons']==2 and d['queue_area_m2']==3
    assert station['node_id']==nodes[d['dock_node_id']]['terminal_id']
    for name,poly in d['polygons_xy_m'].items():
     if name!='common_circulation':parts.append((d['dock_node_id'],name,poly))
   assert station['shared_passage_persons_per_hour']==360
  for a,b in itertools.combinations(parts,2):
   pairs+=1
   assert not poly_overlap(a[2],b[2]),(h,t,a[:2],b[:2])
  for e in lifts:
   assert e['structure_verified'] is False and e['capacity_verified'] is False
   assert e['original_from'] in (next(q for q in previous['added_edges'] if q['id']==e['id'])['from'],next(q for q in previous['added_edges'] if q['id']==e['id'])['to'])
   assert e['max_segment_grade_pct']<=45.00001
   assert e['max_cut_m']<=x['terrain_formation_limit_m']+1e-7 and e['max_fill_m']<=x['terrain_formation_limit_m']+1e-7
   assert e['parameters']['emergency_egress']['max_cut_m']<=x['terrain_formation_limit_m']+.5+1e-7
  rows.append(dict(hub_id=h,terrain=t,lifts=len(lifts),power_kw=sum(e['parameters']['hypothetical_total_peak_power_kW'] for e in lifts),track_length_m=sum(e['length_m'] for e in lifts),egress_length_m=sum(e['parameters']['emergency_egress']['length_m'] for e in lifts),station_sites=len(terminals),shared_sites=sum(len(z['docks'])>1 for z in terminals),queue_slots=2*len(nodes),polygon_pairs_no_overlap=pairs,**counts(h,t,es)))
 result.append(dict(file=file,sha256=hashlib.sha256((P/'w126-access'/file).read_bytes()).hexdigest(),rows=rows,totals={t:{'walk':sum(r['walk']['reachable'] for r in rows if r['terrain']==t),'stepfree':sum(r['stepfree']['reachable'] for r in rows if r['terrain']==t),'lifts':sum(r['lifts'] for r in rows if r['terrain']==t),'power_kw':sum(r['power_kw'] for r in rows if r['terrain']==t),'shared_sites':sum(r['shared_sites'] for r in rows if r['terrain']==t)} for t in ['K5','Hstrict']}))
(P/'w126-access/audit.json').write_text(json.dumps(result,indent=2)+'\n');print([(r['file'],r['totals']) for r in result])
