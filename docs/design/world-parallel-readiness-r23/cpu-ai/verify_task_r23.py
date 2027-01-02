"""R23 task lifecycle/permission/budget tests against actual C ABI.
Separate authored synthetic geometry; hidden truth never enters API.
"""
import argparse,json,pathlib
from verify_frontier_r23 import API,jwrite,sha
HERE=pathlib.Path(__file__).resolve().parent
PRIMARY=(100,0);FALLBACK=(0,50);ID=14001
BLOCK=[0,0,1,0,0,0];HIDDEN=[0,0,2,0,0,0];CLEAR=[0,0,0,0,0,0]
def man(a,b):return abs(a[0]-b[0])+abs(a[1]-b[1])
def configure(a,allow=1,deadline=20,explore=8,wait=2,primary=PRIMARY,fallback=FALLBACK,id=ID):
 s=a.state();assert s.set_task(id,primary,fallback,allow,deadline,explore,wait)==0;return s
def act(s,t,pos,raw,truth,w=3,d=2,primary=PRIMARY):
 assert s.a.select(s.p,t)==0;before=s.task();rc,dr=s.decide(t,pos,primary,w,d,raw);assert rc==0
 goal=s.active();pending=s.task();dst=(pos[0]+dr[0]*50,pos[1]+dr[1]*50)
 i=dst[1]//50*w+dst[0]//50
 commit=int(dr==(0,0) or (0<=dst[0]<w*50 and 0<=dst[1]<d*50 and truth[i]==0))
 new=dst if commit else pos
 progress=man(pos,goal)-man(new,goal)
 assert s.feedback(t,dr,commit,progress)==0
 return new,{'tick':t,'raw':raw,'before':pos,'after':new,'direction':dr,'commit':commit,'progress':progress,'active_goal':goal,'task_before':before,'task_pending':pending,'task_after':s.task(),'state':sha(s.save())}
def branch(a,mode,split=None,allow=1,deadline=20):
 s=configure(a,allow,deadline);pos=(0,0);rows=[]
 for t in range(10):
  if split is not None and t==split:
   b=s.save();q=a.state();assert q.load(b)==0 and q.save()==b;s.close();s=q
  if t==0:raw=BLOCK;truth=BLOCK
  elif t<4:raw=HIDDEN;truth=BLOCK
  else:
   raw=CLEAR if mode=='direct_clear' else HIDDEN
   truth=CLEAR if mode!='blocked' else BLOCK
  pos,row=act(s,t,pos,raw,truth);rows.append(row)
 return {'rows':rows,'position':pos,'task':s.task(),'state':sha(s.save())}
def main():
 p=argparse.ArgumentParser();p.add_argument('--lib',type=pathlib.Path,default=HERE/'liblivs_route_r23.so');p.add_argument('--out',type=pathlib.Path,default=HERE);o=p.parse_args();o.out.mkdir(parents=True,exist_ok=True);a=API(o.lib);tests=[]
 def ck(n,x,d=None):tests.append({'test':n,'pass':bool(x),'detail':d})
 b=branch(a,'blocked');h=branch(a,'hidden_cleared');c=branch(a,'direct_clear')
 ck('現在観測blockedを区別',b['rows'][0]['task_pending'][2]==2)
 ck('最後のblocked記憶・現在unknownを区別',b['rows'][1]['task_pending'][2]==3)
 ck('WAIT予算2で未完の同一タスクをpause',b['rows'][1]['task_after'][1:3]==[2,3] and b['rows'][1]['task_after'][4]==2 and b['rows'][1]['task_after'][8]==0)
 ck('許可済みfallbackは独立した目標位置',b['rows'][2]['active_goal']==FALLBACK and b['rows'][2]['task_pending'][1]==3 and b['rows'][2]['task_after'][7]==1 and b['rows'][2]['task_after'][8]==0)
 ck('fallback到着はprimary完了ではない',b['position']==FALLBACK and b['task'][1]==2 and b['task'][7:9]==[1,0])
 ck('hidden truth alone cannot resume',b==h)
 ck('直観測clearなしで再開しない',h['task'][5]==0 and all(r['task_after'][8]==0 for r in h['rows']))
 ck('直観測clearで同じtask一回再開',c['rows'][4]['task_pending'][0]==ID and c['rows'][4]['task_pending'][1]==1 and c['rows'][4]['task_pending'][5]==1 and c['rows'][4]['active_goal']==PRIMARY)
 ck('実移動結果でprimary到達',c['position']==PRIMARY and c['task'][1:3]==[4,1] and c['task'][8]==1)
 ck('到達後の再送/追加WAITで二重完了なし',c['task'][5]==1 and c['task'][7]==1 and all(r['direction']==(0,0) for r in c['rows'][7:]))
 ck('pause途中保存再開の全状態一致',branch(a,'direct_clear',split=2)==c)
 ck('fallback到達後保存再開の全状態一致',branch(a,'direct_clear',split=3)==c)
 ck('期限過ぎのdirect clearでも再開不可',branch(a,'direct_clear',deadline=4)['task'][1:3]==[5,7] and branch(a,'direct_clear',deadline=4)['task'][8]==0)
 # permission control and task identity/config idempotence
 s=configure(a,allow=0);snap=s.save()
 ck('同一task設定の再送は状態不変',s.set_task(ID,PRIMARY,FALLBACK,0,20,8,2)==0 and s.save()==snap)
 ck('同ID別primaryを拒否',s.set_task(ID,(50,0),FALLBACK,0,20,8,2)!=0 and s.save()==snap)
 pos=(0,0);p0,r0=act(s,0,pos,BLOCK,BLOCK);p1,r1=act(s,1,p0,HIDDEN,BLOCK);p2,r2=act(s,2,p1,HIDDEN,BLOCK)
 ck('fallback権限なしでは同じ未完タスク待機',p2==(0,0) and s.task()[1]==2 and s.task()[6]==0)
 old=s.save();ck('異task permission拒否',s.permission(ID+1,1,1)!=0 and s.save()==old)
 ck('明示許可版1でfallback解放',s.permission(ID,1,1)==0)
 auth=s.save();ck('同一許可版再送無変更',s.permission(ID,1,1)==0 and s.save()==auth)
 ck('古い/矛盾許可拒否',s.permission(ID,0,1)!=0 and s.permission(ID,1,0)!=0 and s.save()==auth)
 pos,r3=act(s,3,p2,HIDDEN,BLOCK)
 ck('許可後の実fallback移動',pos==FALLBACK and s.task()[7:9]==[1,0] and s.task()[9]==1)
 ck('元タスク設定の同一再送は許可変更を戻さない',s.set_task(ID,PRIMARY,FALLBACK,0,20,8,2)==0 and s.task()[9]==1)
 # Denied actual fallback is not arrival or completion.
 s=configure(a);pos=(0,0)
 for t in range(2):pos,_=act(s,t,pos,BLOCK,BLOCK)
 obstacle=BLOCK.copy();obstacle[3]=1
 pos,r=act(s,2,pos,HIDDEN,obstacle)
 ck('観測漏れfallback物理拒否で到着しない',r['commit']==0 and s.task()[7]==0 and s.task()[8]==0 and pos==(0,0))
 # Frontier exploration budget, no hidden truth and no fallback permission.
 s=configure(a,allow=0,deadline=100,explore=3,wait=3,primary=(350,0),fallback=(0,0));pos=(0,0);rows=[]
 truth=[0]*8
 for t in range(9):
  raw=[2]*8
  i=pos[0]//50;raw[i]=0
  if i<7:raw[i+1]=0
  pos,r=act(s,t,pos,raw,truth,w=8,d=1,primary=(350,0));rows.append(r)
 ck('探索予算は実frontier移動3で打切り',s.task()[1:3]==[2,5] and s.task()[3]==3 and pos==(150,0))
 ck('打切り後は無制限frontier徘徊しない',all(r['direction']==(0,0) for r in rows[3:]))
 # Separately bounded fallback exploration.
 s=configure(a,allow=1,deadline=100,explore=2,wait=1,primary=(350,0),fallback=(300,0));pos=(0,0);rows2=[];truth=[0]*7+[1]
 for t in range(9):
  raw=[2]*8;raw[7]=1;i=pos[0]//50;raw[i]=0
  if i<6:raw[i+1]=0
  pos,r=act(s,t,pos,raw,truth,w=8,d=1,primary=(350,0));rows2.append(r)
 ck('fallbackにも独立探索予算2・未達停止',s.task()[1:3]==[2,10] and s.task()[6]==1 and s.task()[7]==0 and pos==(100,0))
 # Pending task observation and permission conflict boundaries
 s=configure(a);assert s.a.select(s.p,0)==0;rc,dr=s.decide(0,(0,0),PRIMARY,3,2,BLOCK);pending=s.save()
 ck('保留中の同候補再送はtask予算増加なし',rc==0 and s.decide(0,(0,0),PRIMARY,3,2,BLOCK)==(0,dr) and s.save()==pending)
 ck('保留中の目標改変拒否',s.decide(0,(0,0),(50,0),3,2,BLOCK)[0]!=0 and s.save()==pending)
 ck('保留中の許可変更拒否',s.permission(ID,1,0)!=0 and s.save()==pending)
 q=a.state();ck('保留checkpoint復帰',q.load(pending)==0 and q.save()==pending)
 ck('同結果確定/再送は予算一度のみ',s.feedback(0,dr,1,0)==0 and q.feedback(0,dr,1,0)==0 and s.save()==q.save() and s.task()[4]==1)
 after=s.save();ck('同feedback再送無変更',s.feedback(0,dr,1,0)==0 and s.save()==after)
 corrupt=bytearray(after);corrupt[-20]^=1
 ck('task込み保存改変拒否',s.load(bytes(corrupt))!=0 and s.save()==after)
 result={'scope':'synthetic task lifecycle, actual CPU C ABI and physical adjudication harness only','pass':sum(x['pass'] for x in tests),'fail':sum(not x['pass'] for x in tests),'tests':tests}
 jwrite(o.out/'TASK-TESTS.json',result);jwrite(o.out/'TASK-CONTROLS.json',{'blocked':b,'hidden_cleared':h,'direct_clear':c,'exploration_budget':rows,'fallback_budget':rows2,'permission_path':[r0,r1,r2,r3]})
 print(json.dumps({'pass':result['pass'],'fail':result['fail'],'failed':[x for x in tests if not x['pass']]},ensure_ascii=False))
 return int(result['fail']>0)
if __name__=='__main__':raise SystemExit(main())
