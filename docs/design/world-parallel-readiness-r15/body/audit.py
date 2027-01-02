from run import *
import sys
# load locked sweep algorithm with original path and no prior-loop execution.
__file__=str(P14/'continuous.py')
s=(P14/'continuous_fast.py').read_text().split('\nn=int(sys.argv[1])')[0]
exec(compile(s,__file__,'exec'))
__file__=str(OUT/'audit.py')
n=int(sys.argv[1]);case=sys.argv[2];r=json.load(open(OUT/f'R15-{case}-{n}.json'));r['start_kind']='R14-terminal'
geom=audit_fast(r)
q=np.array(r['initial_q']);tests=[];worst={}
def check(name,v):
 tests.append((name,bool(v)))
def mx(name,v):worst[name]=max(worst.get(name,0),float(v))
previous=prior15[n]
if case.startswith('release-'):
 previous=next(p for p in json.load(open(OUT/f'R15-near-load-{n}.json'))['phases'] if p['name']=='transfer');check('prior_content_hash',r['prior_sha256']==hashlib.sha256((OUT/f'R15-near-load-{n}.json').read_bytes()).hexdigest())
if case=='anchor':
 pp=OUT/f'R15-release-320-{n}.json';previous=json.load(open(pp));check('prior_content_hash',r['prior_sha256']==hashlib.sha256(pp.read_bytes()).hexdigest())
check('exact_prior_q',np.array_equal(q,np.array(previous['endpoint'])));check('exact_prior_v',np.array_equal(r['initial_v'],previous['velocity']))
v=np.array(r['initial_v'])
for ph in r['phases']:
 dt=ph['duration_s']/n
 for h in ph['history']:
  qn=np.array(h['q']);vn=np.array(h['v']);c=np.array(h['corner_forces_N']);pnt=np.array(h['corner_points']);F=np.array(h['net_force_N']);N=np.array(h['net_moment_Nm']);forces=np.array(h['foot_forces_N']);gaps=np.array(h['gaps_m'])
  ee=np.max(abs(qn-q-dt*vn));ef=np.max(abs(c.sum((0,1))-F));em=np.max(abs(np.cross(pnt,c).sum((0,1))-N));ef2=np.max(abs(c.sum(1)-forces));fr=np.max(abs(c[:,:,[0,2]]).sum(2)-.4*c[:,:,1]);work=(forces[:,[0,2]]*vn[3:].reshape(2,3)[:,[0,2]]).sum(1)*dt
  for name,val,lim in [('integration_m',ee,1e-12),('force_N',ef,1e-5),('moment_Nm',em,1e-5),('foot_force_N',ef2,1e-5),('friction_N',fr,1e-5),('tangent_work_J',max(work),1e-8),('penetration_m',-min(gaps),1e-6),('actuator_balance_N',np.max(abs(np.array(h['relative_force_net_N']))),1e-10),('forward_residual',h['forward_residual'],1e-6),('correction_N',h['correction_max_N'],20+1e-9)]:
   mx(name,val);check(name,val<=lim)
  check('unilateral',min(c[:,:,1].ravel())>=-1e-8);check('positive_gap_force',not any(gg>1e-10 and ff*dt>1e-8 for gg,ff in zip(gaps,forces[:,1])))
  if h['k'] in (0,n//2,len(ph['history'])-1):
   M,b,dat=dyn9(q,v);aa=(vn-v)/dt;ff,nn,_=net(dat,aa);qq=M@aa+b-np.eye(9)[3:9].T@forces.reshape(-1);check('sampled_actual_force',np.max(abs(ff-F))<1e-5);check('sampled_actual_moment',np.max(abs(nn-N))<1e-5);check('sampled_internal_drive_balance',np.max(abs(qq.reshape(3,3).sum(0)))<1e-5)
  q,v=qn,vn
check('endpoint_exact',np.array_equal(q,r['endpoint']));check('endpoint_v_exact',np.array_equal(v,r['velocity']))
check('sweep',geom['pass_'])
o=dict(case=case,n=n,checks=len(tests),passes=sum(x[1] for x in tests),failed=[x for x in tests if not x[1]],worst=worst,geometry=geom)
(OUT/f'AUDIT-{case}-{n}.json').write_text(json.dumps(o,indent=2,default=lambda x:x.item())+'\n')
print(case,n,o['passes'],o['checks'],worst,[(p['phase'],p['pass_']) for p in geom['phases']],flush=True)
