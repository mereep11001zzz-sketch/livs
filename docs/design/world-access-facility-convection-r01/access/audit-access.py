from pathlib import Path
import json,math,numpy as np,hashlib,gzip,collections
P=Path(__file__).resolve().parent.parent; f=P/'w124-access/network-candidate.json';a=json.loads(f.read_text());n={p['hub_id']:p for p in json.loads((P/'w123-terrain/pilot-network.json').read_text())['pilots']};checks=[];bad=[]
def geometry(e,nodes,terrain):
 points=np.asarray(e['points_xyz_m']);d=np.diff(points,axis=0);h=np.linalg.norm(d[:,:2],axis=1);z=np.abs(d[:,2]);eps=1e-6
 zkey='z_K5_m' if terrain=='K5' else 'z_Hstrict_m'
 for j,k in [(0,'from'),(-1,'to')]:
  node=nodes[e[k]];assert np.linalg.norm(points[j]-[node['x_m'],node['y_m'],node[zkey]])<eps
 assert abs(np.hypot(h,z).sum()-e['length_m'])<eps
 assert e['max_cut_m']<=2 and e['max_fill_m']<=2 and e['sample_count']>0
 assert not any(e[k] for k in ['structure_verified','ground_verified','capacity_verified','ownership_verified'])
 params=e['parameters'];assert params['width_clear_m']>=1.8
 if e['kind']=='ramp':
  assert len(h)==params['run_count']*2+1
  assert np.all(z<=.75+eps);assert np.all(h[z<eps]>=2-eps)
  assert np.max(np.divide(z,h,out=np.full_like(z,np.inf),where=h>eps))<=.075+eps
  assert abs(np.max(z/h)*100-params['max_running_grade_pct'])<eps
 else:
  steps=z[h<eps];assert len(steps)==params['step_count']==sum(params['flight_steps']);assert max(params['flight_steps'])<=12
  assert np.min(steps)>=.102-eps and np.max(steps)<=.17+eps and np.ptp(steps)<eps
  assert np.min(h[h>eps])>=.30-eps and params['landing_run_m']>=1.8
 return True
for rec,s in zip(a['pilots'],a['summary']):
 p=n[rec['hub_id']];nn={v['id']:v for v in p['nodes']};ee={v['id']:v for v in p['edges']};ids=set()
 for e in rec['added_edges']:
  assert e['id'] not in ids and e['id'] not in ee;ids.add(e['id'])
  old=ee[e['source_edge_id']];assert old['geometry_class']=='district' and e['from']==old['from'] and e['to']==old['to']
  assert all(nn[e[k]]['nearest_native_cell_id']==p['center_native_cell_id'] for k in ('from','to'))
  geometry(e,nn,rec['terrain'])
 checks.append({'hub_id':p['hub_id'],'terrain':rec['terrain'],'candidate_edges':len(ids),'original_edges_untouched':len(p['edges']),'added_macro_edges':0})
# negative tests for clearance geometry, stair/ramps not misclassified
for typ,mut in [('stairs','bad_step'),('ramp','bad_run'),('ramp','unverified_claim')]:
 rr=next(r for r in a['pilots'] if any(e['kind']==typ for e in r['added_edges']));e=json.loads(json.dumps(next(e for e in rr['added_edges'] if e['kind']==typ)));nn={v['id']:v for v in n[rr['hub_id']]['nodes']}
 if mut=='bad_step':e['parameters']['flight_steps'][0]=20
 elif mut=='bad_run':e['points_xyz_m'][2][2]+=1.5
 else:e['structure_verified']=True
 try:geometry(e,nn,rr['terrain']);ok=False
 except AssertionError:ok=True
 bad.append({'case':mut,'rejected':ok})
 assert ok
raw=f.read_bytes(); gz=gzip.compress(raw,mtime=0);(P/'w124-access/network-candidate.json.gz').write_bytes(gz);assert gzip.decompress(gz)==raw
summ={'scope':'Independent explicit 3D polyline/endpoints/rise/run/length/numerical flags; terrain footprint computed in builder, no geotech or constructed access proof.', 'source_sha256':a['source_sha256'],'network_candidate_json_sha256':hashlib.sha256(raw).hexdigest(),'gzip_sha256':hashlib.sha256(gz).hexdigest(),'checks':checks,'negative_checks':bad,'passed':True}
(P/'w124-access/audit.json').write_text(json.dumps(summ,indent=2)+'\n')
print('verified',sum(x['candidate_edges'] for x in checks),'edges',len(bad),'negative controls; raw',len(raw),'gz',len(gz))
