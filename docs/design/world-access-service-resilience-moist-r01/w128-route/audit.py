from pathlib import Path
import json,hashlib,math,numpy as np,collections
P=Path(__file__).resolve().parent.parent;OUT=P/'w128-route'
exec(compile((P/'w124-access/build-access.py').read_text().split('out=[];summary=[]')[0],'old','exec'))
P=OUT.parent
base=json.load(open(P/'w127-station/flow-expanded.json'));d=json.load(open(OUT/'route-network.json'))
assert d['w128']['source_sha256']==digest(P/'w127-station/flow-expanded.json')
rows=[]
for p,q in zip(base['pilots'],d['pilots']):
 assert p['hub_id']==q['hub_id'] and p['terrain']==q['terrain']
 assert p['terminal_nodes']==q['terminal_nodes'] and p['new_nodes']==q['new_nodes']
 assert p['added_edges']==q['added_edges'][:len(p['added_edges'])]
 terrain=q['terrain'];h=q['hub_id'];orig=next(x for x in old['pilots'] if x['hub_id']==h);nd={n['id']:n for n in orig['nodes']};s=sampler(orig,terrain)
 for e in q['added_edges'][len(p['added_edges']):]:
  a,b=np.array(e['points_xyz_m']);na,nb=nd[e['from']],nd[e['to']]
  assert all(not n['id'].startswith('ALT') for n in [na,nb])
  assert np.allclose(a,[na['x_m'],na['y_m'],na['z_Hstrict_m']]) and np.allclose(b,[nb['x_m'],nb['y_m'],nb['z_Hstrict_m']])
  v=b[:2]-a[:2];ell=np.linalg.norm(v);n=np.array([-v[1],v[0]])/ell;t=np.linspace(0,1,math.ceil(ell/.25)+1);Q=a+t[:,None]*(b-a)
  x=np.concatenate([Q[:,:2]+side*n for side in np.linspace(-1.2,1.2,13)]);z=np.tile(Q[:,2],13);g,ok=s(x)
  assert np.all(ok) and abs(x).max()<=600+1e-7 and abs(g-z).max()<3
  assert abs(b[2]-a[2])/ell<=.05 and e['stepfree_candidate'] and e['kind']=='path'
  assert abs(np.linalg.norm(b-a)-e['length_m'])<1e-6
  rows.append(dict(hub=h,id=e['id'],count=len(x),max_cut_m=float(max(0,(g-z).max())),max_fill_m=float(max(0,(z-g).max())),slope_pct=float(100*abs(b[2]-a[2])/ell),length_m=e['length_m']))
r=d['w128']['results'];assert sum(q['persons'] for h in r for q in h['before'])==108 and sum(q['persons'] for h in r for q in h['after'])==37
assert sum(q['persons'] for h in r for q in h['before'] if q['recovered'])==71
(OUT/'audit.json').write_text(json.dumps(dict(status='conditional',unchanged_station_and_edges=True,rows=rows,total_footprint_samples=sum(x['count'] for x in rows),before=108,after=37),indent=2)+'\n')
print(rows)
