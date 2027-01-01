"""Re-execute actual native raw observations & feedback; independent BFS/frontier and LOS geometry."""
import argparse,json,pathlib,time
import numpy as np
from verify_frontier_r13 import API,sha,jwrite,oracle,TemporalOracle,plus,idx,md
from geometry_observation import fixture,observe
HERE=pathlib.Path(__file__).resolve().parent
def audit(directory,manifest,lib):
 raw=(directory/'trace.jsonl').read_bytes();rows=[json.loads(x) for x in raw.splitlines() if x]
 gd=directory/'grids';meta=json.load(open(gd/'meta.json'));w=meta['width'];d=meta['depth'];origin=(meta['origin_x'],meta['origin_z'])
 fix=fixture(manifest);a=API(lib);s=a.state();lastmodel=sha(s.save());previous=None;prior=None;temporal=TemporalOracle(w,d);mem=[2]*(w*d);grids={};checks=0;fail=[];steps=[];totalcells=0;geometry_mismatches=0
 decisions=0;moves=0;blocked=0;wait=0;targets=set();arrival=None;opt=0;oracle_kinds={};memory_revision=0;raw_visible=[]
 def ck(ok,name,t,detail=None):
  nonlocal checks
  checks+=1
  if not ok:fail.append({'tick':t,'name':name,'detail':detail})
 def cell(p):return ((p[0]-origin[0])//50,(p[1]-origin[1])//50)
 for row in rows:
  e=row.get('route')
  if not e:previous=row['player'];prior=row;continue
  tick=e['tick'];target=e['target'];cur=row['player'];dr=tuple(e['direction']);commit=e['committed'];progress=e['progress_mm'];key=e['grid_hash'];decisions+=1;targets.add(tuple(target))
  if previous is None or prior is None:raise ValueError('initial observation lacks prior state')
  if key not in grids:grids[key]=(gd/(key+'.bin')).read_bytes()
  obs=grids[key];totalcells+=len(obs)
  ck(len(obs)==w*d and sha(obs)==key and max(obs)<=2,'grid length/hash/value',tick)
  ck(e['observer']==previous,'observer matches prior authoritative position',tick)
  expected,occ,candidates=observe(meta,fix,prior,e['observer'],e['heading']);g=np.frombuffer(obs,dtype=np.uint8)
  mism=np.flatnonzero(expected!=g);geometry_mismatches+=len(mism)
  ck(len(mism)==0,'independent analytic LOS AND occupancy grid',tick,{'count':len(mism),'examples':[[int(j),int(expected[j]),int(g[j])] for j in mism[:8]]} if len(mism) else None)
  ck(int(np.sum(g!=2))==e['known'] and int(np.sum(g==2))==e['unknown'] and occ==e['occluded'],'visible/unknown/occluded counts',tick)
  old=mem.copy();mem,failed=temporal.observe(tick,obs);memory_revision+=int(mem!=old)
  known=sum(v!=2 for v in mem)
  ck(lastmodel==sha(s.save())==e['model_before'],'before checkpoint SHA',tick)
  rc,p=s.decide(tick,previous,target,w,d,obs,origin,meta['resolution_mm'])
  ck(rc==0 and p==dr,'independent actual C ABI decision',tick)
  accepted,kind=oracle(w,d,mem,cell(previous),cell(target),failed,dr);temporal.proposal(cell(previous),dr)
  ck(accepted,'independent known-goal/frontier optimal stage',tick,kind);opt+=accepted;oracle_kinds[kind]=oracle_kinds.get(kind,0)+1
  st=s.ostats();ck(st[0]==memory_revision and st[1]==known and st[2]==w*d-known and st[7]==e['known'],'epistemic memory from observations only',tick,st)
  ck(row['tick']==tick+1==row['physics_tick'],'shared physics/authority tick',tick)
  ck(progress==md(previous,target)-md(cur,target),'independent actual progress',tick)
  ck(commit==int(dr==(0,0) or cur!=previous),'actual displacement commitment',tick)
  ck(md(previous,cur)<=50,'max50mm physical step',tick)
  if dr==(0,0):wait+=1
  elif commit:moves+=1
  else:blocked+=1
  ck(s.feedback(tick,dr,commit,progress)==0,'actual feedback reexecution',tick)
  temporal.feedback(tick,cell(previous),dr,commit)
  tm=s.tstats();expected_tm=[len(temporal.records),sum(v['eligible'] for v in temporal.records.values()),temporal.retry_proposals,temporal.retry_success,temporal.retry_denials,temporal.transition_releases]
  ck(tm[:6]==expected_tm,'independent temporal failed-edge evidence/cooldown',tick,{'actual':tm,'expected_prefix':expected_tm})
  after=sha(s.save());ck(after==e['model_after'],'after checkpoint SHA',tick);lastmodel=after
  if cur==target and arrival is None:arrival=row['tick']
  steps.append({'tick':tick,'before':previous,'after':cur,'dir':dr,'heading':e['heading'],'committed':commit,'kind':kind,'known_memory':known,'raw_visible':e['known'],'grid_hash':key,'revision':memory_revision,'temporal_stats':tm})
  raw_visible.append(e['known']);previous=cur;prior=row
 ck(s.save()==(directory/'route.bin').read_bytes(),'final route checkpoint byte exact',-1)
 ck(len(targets)==1,'one target only, no explicit waypoints',-1)
 ck(totalcells==w*d*decisions,'all supplied raw cells counted',-1)
 return {'scope':'actual W142 candidate local radius/FOV geometric LOS and conservative occupancy; independent numpy observer and BFS frontier with temporal failure evidence; not human vision or full product','trace_sha256':sha(raw),'route_sha256':sha((directory/'route.bin').read_bytes()),'manifest_sha256':sha(manifest.read_bytes()),'meta':meta,'grid_versions':len(grids),'decisions':decisions,'moves':moves,'blocked':blocked,'wait':wait,'targets':[list(x) for x in sorted(targets)],'arrival_tick':arrival,'final':rows[-1]['player'],'stats':s.stats(),'observation_stats':s.ostats(),'temporal_stats':s.tstats(),'oracle_accepted':opt,'oracle_kinds':oracle_kinds,'geometry_cells_compared':totalcells,'geometry_cell_mismatches':geometry_mismatches,'visible_minmax':[min(raw_visible),max(raw_visible)],'checks':checks,'failures':fail,'steps':steps}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--directory',type=pathlib.Path,required=True);p.add_argument('--manifest',type=pathlib.Path,required=True);p.add_argument('--lib',type=pathlib.Path,default=HERE/'liblivs_route_r13.so');p.add_argument('--out',type=pathlib.Path,required=True);o=p.parse_args()
 r=audit(o.directory,o.manifest,o.lib);jwrite(o.out,r);print(json.dumps({k:v for k,v in r.items() if k!='steps'},ensure_ascii=False));raise SystemExit(bool(r['failures']))
