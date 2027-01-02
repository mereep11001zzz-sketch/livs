"""R13 temporal validity controls; frozen R12 negative is separate immutable replay."""
import argparse,json,pathlib
from verify_frontier_r15 import API,TemporalOracle,oracle,jwrite,sha
HERE=pathlib.Path(__file__).resolve().parent
CLEAR=[0,0,0];HIDDEN=[0,2,2];B=[0,1,0]
def run(a,seq,split=None):
 s=a.state();p=(0,0);goal=(2,0);o=TemporalOracle(3,1);rows=[];fails=[]
 for j,(tick,g,physical_blocked) in enumerate(seq):
  if split is not None and j==split:
   snap=s.save();q=a.state();assert q.load(snap)==0 and q.save()==snap;s.close();s=q
  mem,failed=o.observe(tick,g)
  rc,dr=s.decide(tick,(p[0]*50,p[1]*50),(100,0),3,1,g)
  assert rc==0
  ok,kind=oracle(3,1,mem,p,goal,failed,dr)
  if not ok:fails.append([tick,kind,dr])
  o.proposal(p,dr)
  before=p;comm=1
  if dr!=(0,0):
   if physical_blocked:comm=0
   else:p=(p[0]+dr[0],p[1]+dr[1])
  progress=50*(abs(2-before[0])-abs(2-p[0]))
  assert s.feedback(tick,dr,comm,progress)==0
  o.feedback(tick,before,dr,comm)
  stat=s.tstats();match=(stat[:6]==[len(o.records),sum(x['eligible'] for x in o.records.values()),o.retry_proposals,o.retry_success,o.retry_denials,o.transition_releases])
  if not match:fails.append([tick,'temporal stats mismatch',stat])
  rows.append({'tick':tick,'raw':g,'direction':dr,'position':p,'committed':comm,'progress_mm':progress,'temporal_stats':stat,'route_stats':s.stats(),'obs_stats':s.ostats(),'state':sha(s.save())})
 return {'rows':rows,'final':p,'oracle_failures':fails,'state':sha(s.save())}

def main():
 p=argparse.ArgumentParser();p.add_argument('--lib',type=pathlib.Path,default=HERE/'liblivs_route_r15.so');p.add_argument('--out',type=pathlib.Path,default=HERE);args=p.parse_args();args.out.mkdir(parents=True,exist_ok=True);a=API(args.lib);tests=[]
 def ck(n,ok,detail=None):tests.append({'test':n,'pass':bool(ok),'detail':detail})
 initial=[(0,CLEAR,True)]
 same=initial+[(1,HIDDEN,False),(2,CLEAR,False),(3,CLEAR,False),(4,CLEAR,False)]
 reopen=run(a,same)
 ck('R12否定の修正：未観測＋二度の同じclearで再開',[r['direction'] for r in reopen['rows']]==[(1,0),(0,0),(0,0),(1,0),(1,0)] and reopen['final']==(2,0))
 ck('再開成功は権威結果によってのみ成立',reopen['rows'][3]['committed']==1 and reopen['rows'][3]['temporal_stats'][3]==1)
 ck('拒否直後の保存再開から同時系列完全一致',run(a,same,split=1)==reopen)
 explicit=run(a,initial+[(1,B,True),(2,CLEAR,False),(3,CLEAR,False)])
 ck('観測blocked→clearで即時再開',explicit['rows'][1]['direction']==(0,0) and explicit['rows'][2]['direction']==(1,0) and explicit['rows'][2]['temporal_stats'][5]==1)
 hidden=run(a,initial+[(t,HIDDEN,False) for t in range(1,25)])
 ck('隠れた真値だけ変わっても永続WAIT',all(r['direction']==(0,0) for r in hidden['rows'][1:]) and hidden['rows'][-1]['temporal_stats'][2]==0)
 one=run(a,initial+[(t,[0,2,0],False) for t in range(1,25)])
 ck('片端clearだけでは解除しない',all(r['direction']==(0,0) for r in one['rows'][1:]))
 gap=run(a,initial+[(1,CLEAR,False),(3,CLEAR,False),(4,CLEAR,False)])
 ck('生観測時刻の欠落が連続証拠を解除',[r['direction'] for r in gap['rows']]==[(1,0),(0,0),(0,0),(1,0)])
 halted=run(a,[(t,CLEAR,True) for t in range(131)])
 actual=[r['tick'] for r in halted['rows'] if r['direction']!=(0,0)]
 ck('固定遮蔽・同じclearでも再試行は指数冷却で有限頻度',actual==[0,2,6,14,30,62,126],actual)
 ck('固定物理障害を通過・到着と誤認しない',halted['final']==(0,0) and halted['rows'][-1]['temporal_stats'][4]==6 and halted['rows'][-1]['temporal_stats'][3]==0)
 late=run(a,[(t,CLEAR,(t<65)) for t in range(130)])
 at=[r['tick'] for r in late['rows'] if r['position']==(2,0)]
 ck('長期固定障害が後に解除しても次の有根拠試行で復帰',at and at[0]==127 and late['rows'][-1]['temporal_stats'][3]==1,at[:1])
 ck('全シナリオ独立時刻メモリ/経路oracle一致',all(not r['oracle_failures'] for r in [reopen,explicit,hidden,one,gap,halted,late]))
 # Two already-prepared states with same observation but different hidden physical truth.
 s=a.state();q=a.state()
 for v in (s,q):
  assert v.decide(0,(0,0),(100,0),3,1,CLEAR)==(0,(1,0))
  assert v.feedback(0,(1,0),0,0)==0
  assert v.decide(1,(0,0),(100,0),3,1,HIDDEN)==(0,(0,0))
  assert v.feedback(1,(0,0),1,0)==0
 ck('隠れた真値の差を状態に混入させない',s.save()==q.save())
 for v in (s,q):
  assert v.decide(2,(0,0),(100,0),3,1,CLEAR)==(0,(0,0))
  assert v.feedback(2,(0,0),1,0)==0
 rc,dr=s.decide(3,(0,0),(100,0),3,1,CLEAR);pending=s.save()
 ck('試行前同一提案再送無変更',rc==0 and dr==(1,0) and s.decide(3,(0,0),(100,0),3,1,CLEAR)==(0,dr) and s.save()==pending)
 ck('試行前の異観測再送拒否',s.decide(3,(0,0),(100,0),3,1,HIDDEN)[0]!=0 and s.save()==pending)
 ck('試行保留checkpointを復帰',q.load(pending)==0 and q.save()==pending)
 ck('保留復帰から同拒否・成功が異なる結果のみ反映',s.feedback(3,dr,0,0)==0 and q.feedback(3,dr,1,50)==0 and s.tstats()[4]==1 and q.tstats()[3]==1)
 after=s.save();ck('同拒否再送は冷却回数を二重増加させない',s.feedback(3,dr,0,0)==0 and s.save()==after)
 ck('矛盾再送拒否',s.feedback(3,dr,1,50)!=0 and s.save()==after)
 ck('古いtick再試行拒否',s.decide(2,(0,0),(100,0),3,1,CLEAR)[0]!=0 and s.save()==after)
 # Unrelated memory changes don't release record; original endpoint evidence remains required.
 w,d=4,2;g=[0]*8;g[4]=g[5]=g[6]=g[7]=1;s=a.state();assert s.decide(0,(0,0),(150,0),w,d,g)==(0,(1,0));s.feedback(0,(1,0),0,0)
 u=g.copy();u[1]=2;u[3]=1
 rc,dr=s.decide(1,(0,0),(150,0),w,d,u);ck('無関係endpoint変化は記録を消さない',rc==0 and dr==(0,0) and s.tstats()[0]==1 and s.tstats()[5]==0)
 s.feedback(1,dr,1,0)
 result={'scope':'synthetic temporal control + actual C ABI, stationary truth only harness, no D native claim','pass':sum(x['pass'] for x in tests),'fail':sum(not x['pass'] for x in tests),'tests':tests}
 jwrite(args.out/'TEMPORAL-TESTS.json',result);jwrite(args.out/'TEMPORAL-CONTROLS.json',{'same_class_reopen':reopen,'explicit_transition':explicit,'hidden_after_clear':hidden,'one_endpoint':one,'observation_gap':gap,'stationary':halted,'late_actual_clear':late})
 print(json.dumps({'pass':result['pass'],'fail':result['fail'],'failed':[x for x in tests if not x['pass']]},ensure_ascii=False))
 return int(result['fail']>0)
if __name__=='__main__':raise SystemExit(main())
