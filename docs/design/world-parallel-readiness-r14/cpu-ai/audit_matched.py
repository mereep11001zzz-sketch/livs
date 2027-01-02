"""Independent matched hidden branch + denied layout controls, actual native output only."""
import argparse,pathlib,json
from verify_frontier_r14 import API,sha,jwrite
def rows(p):return [json.loads(x) for x in (p/'trace.jsonl').read_text().splitlines()]
def route_prefix(p,t=421):return [x for x in rows(p) if x.get('route') and x['route']['tick']<t]
def matched(direct,hidden,blocked):
 a,b,c=[route_prefix(p) for p in (direct,hidden,blocked)]
 assert len(a)==len(b)==len(c)
 n=len(a);pair_ab=0;pair_bc=0;raw_bc=0
 for x,y,z in zip(a,b,c):
  pair_ab+=int(x['route']==y['route'] and x['task']==y['task'] and x['player']==y['player'] and x['bodies']==y['bodies'])
  pair_bc+=int(y['route']==z['route'] and y['task']==z['task'] and y['player']==z['player'])
  key=y['route']['grid_hash'];raw_bc+=int(key==z['route']['grid_hash'] and (hidden/'grids'/(key+'.bin')).read_bytes()==(blocked/'grids'/(key+'.bin')).read_bytes())
 different=b[-1]['bodies']!=c[-1]['bodies']
 return {'scope':'actual matched prefix through tick420, hidden physical differences not fed to AI; beyond current observation branch diverges deliberately','decisions':n,'direct_hidden_full_relevant_matches':pair_ab,'hidden_blocked_observation_model_task_matches':pair_bc,'hidden_blocked_grid_byte_matches':raw_bc,'hidden_body_truth_differs':different,'pass':pair_ab==n and pair_bc==n and raw_bc==n and different}
def denied(b,lib):
 r=rows(b);a=API(lib);s=a.state();zero=s.task();cnt=0;bad=[]
 for i,x in enumerate(r):
  if x.get('route') or x['task']!=zero:bad.append(i)
  if x['action'] in ('task-request','route-request','permission-request') and x['result'].startswith('denied'):
   cnt+=1
   if (i==0 and x['tick']!=0) or (i>0 and (r[i-1]['tick']!=x['tick'] or r[i-1]['player']!=x['player'])):bad.append(i)
 exact=s.save()==(b/'route.bin').read_bytes()
 return {'scope':'B fixture denies A task/route, no task execution','denied_requests':cnt,'bad_rows':bad,'route_initial_state_exact':exact,'pass':cnt>=2 and not bad and exact}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base',type=pathlib.Path,required=True);p.add_argument('--lib',type=pathlib.Path,default=pathlib.Path(__file__).resolve().parent/'liblivs_route_r14.so');p.add_argument('--out',type=pathlib.Path,required=True);o=p.parse_args()
 r={'matched':matched(o.base/'A-alt78',o.base/'A-hidden',o.base/'A-blocked'),'denied_layout':denied(o.base/'B-full-test-room',o.lib)}
 jwrite(o.out,r);print(json.dumps(r,ensure_ascii=False));raise SystemExit(not all(x['pass'] for x in r.values()))
