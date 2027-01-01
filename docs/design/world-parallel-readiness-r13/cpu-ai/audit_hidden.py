"""Matched real hidden-moving vs stationary-from-view control; compare only actual observation/AI records."""
import pathlib,argparse,json,hashlib
from verify_frontier_r13 import sha,jwrite
def audit(a,b):
 rows=[[json.loads(x) for x in (p/'trace.jsonl').read_text().splitlines()] for p in (a,b)]
 r=[[x['route'] for x in v if x.get('route')] for v in rows]
 assert len(r[0])==len(r[1])
 keys=('tick','target','direction','committed','progress_mm','grid_hash','observer','heading','known','unknown','occluded','model_before','model_after')
 equal=sum(all(x[k]==y[k] for k in keys) for x,y in zip(*r))
 distinct=(rows[0][-1]['bodies']!=rows[1][-1]['bodies'])
 state_equal=(a/'route.bin').read_bytes()==(b/'route.bin').read_bytes()
 all_grids=sum(x['grid_hash']==y['grid_hash'] and (a/'grids'/(x['grid_hash']+'.bin')).read_bytes()==(b/'grids'/(y['grid_hash']+'.bin')).read_bytes() for x,y in zip(*r))
 return {'scope':'actual W142 distant obstruction truth differs but fixed location/heading visible observations identical; not a movement/retry test','matched_decisions':len(r[0]),'matched_observation_and_model_rows':equal,'matched_raw_grid_bytes':all_grids,'final_route_state_exact':state_equal,'actual_hidden_body_pose_differs':distinct,'moving_final_bodies':rows[0][-1]['bodies'],'stationary_final_bodies':rows[1][-1]['bodies'],'moving_trace_sha256':sha((a/'trace.jsonl').read_bytes()),'stationary_trace_sha256':sha((b/'trace.jsonl').read_bytes()),'route_sha256':sha((a/'route.bin').read_bytes()),'pass':equal==len(r[0]) and all_grids==len(r[0]) and state_equal and distinct}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--moving',type=pathlib.Path,required=True);p.add_argument('--stationary',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);o=p.parse_args()
 d=audit(o.moving,o.stationary);jwrite(o.out,d);print(json.dumps({k:v for k,v in d.items() if 'bodies' not in k},ensure_ascii=False));raise SystemExit(not d['pass'])
