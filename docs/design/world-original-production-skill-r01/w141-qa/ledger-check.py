from importlib.util import spec_from_file_location,module_from_spec
import tempfile,copy,concurrent.futures,sqlite3,random
D=ROOT/'w141-ledger';spec=spec_from_file_location('w141qa_door',D/'door_ledger.py');m=module_from_spec(spec);spec.loader.exec_module(m)
A=m.A;B=m.B;aya,ren,mio,sora,*_=m.SEED['actors'];ck('E15/E16 exact prior transactional source',sha(D/'source/ledger.py')==sha(W140/'w140-ledger/ledger.py') and m.create is m.base.create and m.submit is m.base.submit and set(m.SEED['doors'])=={A,B})
for k in [0,17,39,67,90]:
 a=np.deg2rad(k);v=np.asarray(m.marker_native(k));ck('FX01 independent geometric marker '+str(k),np.max(abs(v-[.95*np.cos(a),0,-.95*np.sin(a)]))<1e-9 and abs(np.linalg.norm(v)-.95)<1e-9)
# Independent rotating rectangle geometry oracle: sample distances to actual world polygon edges; use conservative Lipschitz certificate when outside.
def polygon_distance(P,theta):
 c=np.cos(theta);s=np.sin(theta);R=np.stack([np.stack([c,-s],axis=-1),np.stack([s,c],axis=-1)],axis=-2);corners=np.asarray([[0,-.02],[.95,-.02],[.95,.02],[0,.02]]);v=np.einsum('kij,lj->kli',R,corners);e=np.roll(v,-1,axis=1)-v;d=P-v;u=np.clip(np.sum(d*e,axis=-1)/np.sum(e*e,axis=-1),0,1);distance=np.linalg.norm(d-u[...,None]*e,axis=-1);cross=e[...,0]*d[...,1]-e[...,1]*d[...,0];inside=(cross>=-1e-13).all(1);return np.where(inside,0,distance.min(1))
rng=np.random.default_rng(611941);unresolved=[];hold=[]
for i in range(128):
 x,y=rng.integers(-800,1300,size=2)/1000;r=float(rng.integers(10,170))/1000;f,t=rng.integers(0,91,size=2);a,b=sorted(np.deg2rad([f,t]));angle=np.linspace(a,b,12001);q=polygon_distance(np.array([x,y]),angle);approx=float(q.min());eps=np.hypot(.95,.02)*(b-a)/24000;expected=True if approx<=r+1e-9 else False if approx-eps>r+1e-9 else None;actual=m.min_sweep_distance(x,y,int(f),int(t));out=actual<=r+1e-9
 if expected is None:unresolved.append(i);pending('door heldout '+str(i)+' sample certainty','Lipschitz interval crosses threshold; not counted pass')
 else:ck('door independently sampled/certified sweep '+str(i),out==expected and actual<=approx+1e-9 and actual>=approx-eps-1e-8,{'x':float(x),'y':float(y),'radius':r,'angle':[int(f),int(t)],'certified':expected,'actual_min_m':actual,'oracle_upper_m':approx,'oracle_lower_m':max(0,approx-eps)})
 hold.append([float(x),float(y),r,int(f),int(t),expected])
(P/'door-heldout.json').write_text(json.dumps(hold,indent=2));ck('door exact corner tangency & outside epsilon',abs(m.min_sweep_distance(.97,0,0,0)-.02)<1e-12 and m.min_sweep_distance(.971,0,0,0)>.02+1e-9)
canon=lambda x:json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False);h=lambda x:hashlib.sha256(canon(x).encode()).hexdigest()
with tempfile.TemporaryDirectory(prefix='qa141-door-') as td:
 p=Path(td)/'a.db';m.create(p)
 def get():return m.verify(p)
 def c(rid,actor,act,payload,t=12):return m.cmd(rid,actor,act,payload,t)
 def setc(rid,actor,id,target,rev,t=12):return c(rid,actor,'set_door_angle',{'door_id':id,'target_deg':target,'expected_revision':rev},t)
 def op(name,event,accept):
  before=get();q=m.submit(p,event);after=get();ck('door QA '+name,(q['status']=='accepted')==accept and after['seq']==before['seq']+1 and (accept or after['state']==before['state']),q);return q
 op('unauthorized A',setc('qa-unauth',mio,A,90,0),False)
 P0=np.array([.61,.54]);rad=.055;clear0=polygon_distance(P0,np.array([0.,np.pi/2]));mid=polygon_distance(P0,np.linspace(0,np.pi/2,12001));ck('door QA own obstacle endpoints clean continuous sweep hit',np.min(clear0)>rad and np.min(mid)<=rad)
 op('place new obstacle',c('qa-ob',aya,'place_obstacle',{'obstacle_id':'qa-blocker','east_mm':610,'north_mm':540,'radius_mm':55}),True)
 q=op('obstructed A rejects full transition',setc('qa-hit',ren,A,90,0),False);ck('door QA obstruction identifies own blocker',q.get('blocking_obstacle_ids')==['qa-blocker'])
 op('remove obstacle',c('qa-remove',aya,'remove_obstacle',{'obstacle_id':'qa-blocker'}),True)
 e=setc('qa-open',ren,A,90,0);q=op('authorized A opens',e,True);ss=get();ck('door QA A opens B remains closed with ownership/IDs',(ss['state']['doors'][A]['angle_deg'],ss['state']['doors'][B]['angle_deg'])==(90,0) and ss['state']['doors'][A]['revision']==1 and ss['state']['doors'][B]['revision']==0 and ss['state']['doors'][B]['owner']==sora)
 ck('door QA duplicate idempotent no revision/state mutation',m.submit(p,e)==q and get()==ss)
 try:m.submit(p,setc('qa-open',ren,A,45,1));bad=False
 except m.LedgerError:bad=True
 ck('door QA conflicting same request rejected without append',bad and get()==ss)
 op('stale expected revision',setc('qa-stale',ren,A,45,0),False)
 op('future denied unauthorized clock',setc('qa-future',mio,A,0,1,999999),False);ck('door QA denied future time stable clock',get()['last_now_min']==12)
 op('open cannot lock',c('qa-lock-open',aya,'set_door_lock',{'door_id':A,'locked':True,'expected_revision':1}),False)
 op('close A valid',setc('qa-close',ren,A,0,1,13),True)
 op('lock A valid',c('qa-lock',aya,'set_door_lock',{'door_id':A,'locked':True,'expected_revision':2},13),True)
 op('locked denies change',setc('qa-locked',ren,A,90,3,13),False)
 op('unlock valid',c('qa-unlock',aya,'set_door_lock',{'door_id':A,'locked':False,'expected_revision':3},14),True)
 op('open again',setc('qa-again',aya,A,90,4,14),True)
 ck('door QA verified restart exact independent final state',get()['state']['doors'][A]['angle_deg']==90 and get()['state']['doors'][A]['revision']==5 and get()['state']['doors'][B]['angle_deg']==0)
 # Raw event hash chain independently compute digest, no candidate event_digest used.
 db=sqlite3.connect(p);db.row_factory=sqlite3.Row;prev=h({'kind':'fixture-genesis-v1','seed':m.SEED});ok=True
 for i,e in enumerate(db.execute('SELECT * FROM events ORDER BY seq'),1):
  z=json.loads(e['command']);q=json.loads(e['result']);calc=h({'schema':'W140-event-v1','seq':i,'request_id':e['request_id'],'command_hash':h(z),'previous_hash':prev,'result':q,'state_hash':e['state_hash']});ok &= calc==e['event_hash'] and prev==e['previous_hash'] and i==e['seq'];prev=calc
 ck('door QA independent SQLite event chain digest',ok and prev==get()['head_hash']);db.close()
 for point,rc,committed in [('after_append',71,False),('after_projection',72,False),('after_commit',73,True)]:
  f=Path(td)/(point+'.db');m.create(f);event=setc('qa-crash',aya,A,90,0)
  script='import sys,json;sys.path.insert(0,sys.argv[1]);import door_ledger as d;d.submit(sys.argv[2],json.loads(sys.argv[3]),sys.argv[4])';r=subprocess.run(['python','-c',script,str(D),str(f),json.dumps(event),point],capture_output=True);s=m.verify(f);ck('door QA actual crash restart '+point,r.returncode==rc and s['seq']==int(committed) and s['state']['doors'][A]['angle_deg']==90*int(committed) and s['state']['doors'][B]['angle_deg']==0);q=m.submit(f,event);ck('door QA retry after crash '+point,m.submit(f,event)==q and m.verify(f)['seq']==1 and m.verify(f)['state']['doors'][A]['revision']==1)
 f=Path(td)/'concurrent.db';m.create(f);event=setc('qa-race',aya,A,90,0)
 with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:result=list(ex.map(lambda _:m.submit(f,event),range(6)))
 ck('door QA 6 actual concurrent identical requests exactly one append',len(set(map(canon,result)))==1 and m.verify(f)['seq']==1 and m.verify(f)['state']['doors'][A]['revision']==1)
pending('door real engine, dynamic collision and integrated cross-lane asset identity','fixture-local sweep and exact local state; no actual culling/render/scene runtime or distributed consensus')
