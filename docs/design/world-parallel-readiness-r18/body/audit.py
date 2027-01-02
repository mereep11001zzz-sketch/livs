from model import *
import ast,sys
# Reuse locked analytic leg IK Lipschitz bound, extend to planar arm angle endpoint bounds.
P7=OUT18.parents[1]/'parallel-r07/representative/run.py';M7=json.load(open(P7.parent.parent/'PUBLICATION-MANIFEST.json'));sha=hashlib.sha256(P7.read_bytes()).hexdigest();assert sha==next(x['sha256'] for x in M7['files'] if x['path']=='representative/run.py')==hashlib.sha256((P7.parent.parent/'readback/restored/representative/run.py').read_bytes()).hexdigest();fn=next(x for x in ast.parse(P7.read_text()).body if isinstance(x,ast.FunctionDef) and x.name=='speed_bounds');exec(compile(ast.Module(body=[fn],type_ignores=[]),'locked-R07','exec'))
def bound18(a,b):
 bs=[]
 for j,z in [(6,pa['lat']),(3,-pa['lat'])]:
  rb=speed_bounds(a[:3]+[0,0,z],b[:3]+[0,0,z],a[j:j+3],b[j:j+3],pa)
  if rb is None:return None
  bs.append(rb[0])
 h=float(np.linalg.norm(b[:3]-a[:3]));d=b-a
 for leg in (0,1):
  i=9+2*leg;bs.append(h+ARM_L[0]*abs(d[i])+ARM_L[1]*abs(d[i]+d[i+1]))
 return max(*bs,h,float(np.linalg.norm(d[3:6])),float(np.linalg.norm(d[6:9])))
def metrics18(q,o):
 st=state13(q);lo,up,pair,fb=Q4.exact_space(st,o);boxmargin=1e9
 for a,b in st['feet']:
  for _,c,d in o:
   boxmargin=min(boxmargin,.001-float(np.min(np.minimum(b,d)-np.maximum(a,c))))
 return float(lo+.001),float(boxmargin),pair,fb
def hand_plane_bound(a,b):
 da=b-a;H0=arm_kin(a,0)[3];H1=arm_kin(b,0)[3];L=float(np.linalg.norm(da[:3])+ARM_L[0]*abs(da[9])+ARM_L[1]*abs(da[9]+da[10]));mid=arm_kin((a+b)/2,0)[3]
 possible=mid[0]+L/2>=.7+HAND_HALF[0] and mid[0]-L/2<=1.5-HAND_HALF[0] and abs(mid[2])-L/2<=.7-HAND_HALF[2]
 curve=ARM_L[0]*da[9]**2+ARM_L[1]*(da[9]+da[10])**2
 lower=min(H0[1],H1[1])-HAND_HALF[1]-.7-curve/8
 return (not possible or lower>=-1e-6),lower
def verify_interval(a,b,o):
 stack=[(a,b,0)];n=0;worst=1e9
 while stack:
  lo,hi,dep=stack.pop();L=bound18(lo,hi)
  if L is None:return False,n,dict(reason='IK bound')
  mid=(lo+hi)/2;cm,bm,pair,fb=metrics18(mid,o);plane,pb=hand_plane_bound(lo,hi)
  if cm< -1e-9 or bm< -1e-9 or fb:return False,n,dict(reason='midpoint collision',capsule_margin_m=cm,box_margin_m=bm,pair=pair,boxhits=fb)
  if cm>=L/2 and bm>=L/2 and plane:
   n+=1;worst=min(worst,cm-L/2,bm-L/2);continue
  if dep>=15:return False,n,dict(reason='continuous bound unresolved',capsule_margin_m=cm-L/2,box_margin_m=bm-L/2,palm_plane_lower_m=pb)
  stack.extend([(lo,mid,dep+1),(mid,hi,dep+1)])
 return True,n,dict(min_margin_m=worst)
def audit(n,case):
 r=json.load(open(OUT18/f'R18-{case}-{n}.json'));q=np.array(r['initial_q']);v=np.array(r['initial_v']);checks=[];fails=[];worst={};geo=0;anchor=[None,None];cum=[0.,0.]
 def ck(label,val,limit):
  good=bool(val<=limit);checks.append(good);worst[label]=max(worst.get(label,0),float(val));
  if not good:fails.append(dict(label=label,value=float(val),limit=limit))
 def truth(label,val):
  good=bool(val);checks.append(good)
  if not good:fails.append(dict(label=label))
 truth('exact_R17_leg_state',np.array_equal(q[:9],R17END[n]['endpoint']) and np.array_equal(v[:9],R17END[n]['velocity']))
 truth('prior_sha',r['prior_sha256']==hashlib.sha256((P17/f'R17-optimized-fast-0.25-new-{n}.json').read_bytes()).hexdigest())
 for p0 in r['phases']:
  dt=p0['duration_s']/n
  for h in p0['history']:
   q1=np.array(h['q']);v1=np.array(h['v']);F=np.array(h['net_force_N']);N=np.array(h['net_moment_Nm']);P=np.array(h['corner_points']);fc=np.array(h['corner_forces_N']).reshape(-1,3);f=np.array(h['contact_force_N']);L=bound18(q,q1);pl,pb=hand_plane_bound(q,q1)
   ck('integration',np.max(abs(q1-q-dt*v1)),1e-12);ck('force',np.max(abs(fc.sum(0)-F)),1e-5);ck('moment',np.max(abs(np.cross(P,fc).sum(0)-N)),1e-5);ck('per-contact-force',np.max(abs(fc.reshape(3,4,3).sum(1)-f)),1e-5);ck('friction',max(0,np.max(abs(fc[:,[0,2]]).sum(1)-.4*fc[:,1])),1e-5);ck('normal_nonnegative',max(0,-min(fc[:,1])),1e-8);ck('forward',h['forward_residual'],1e-6);ck('internal_balance',np.max(abs(np.array(h['internal_net_force_N']))),1e-8);ck('translation_correction',np.max(abs(np.array(h['correction'][:6]))),20+1e-9);ck('angular_correction',np.max(abs(np.array(h['correction'][6:]))),3+1e-9);ck('tangent_work',h['max_tangent_work_J'],1e-8);ck('floor',max(0,.04-min(q1[4],q1[7],q[4],q[7])),1e-6)
   if h['active'][2]:ck('actual_palm_contact_gap',abs(h['actual_hand_gap_m']),1e-10)
   if h['k'] in (0,n//2,len(p0['history'])-1):
    M,b,dat=dyn13(q,v);a=(v1-v)/dt;ff,nn,_=net(dat,a);ck('independent_body_arm_force',np.max(abs(ff-F)),1e-5);ck('independent_body_arm_moment',np.max(abs(nn-N)),1e-5)
   # geometry anchored Lipschitz certificate or adaptive midpoint fallback.
   for i,o in enumerate(obs):
    if anchor[i] is None:anchor[i]=min(metrics18(q,o)[:2]);cum[i]=0.
    if L is not None and anchor[i]-cum[i]-L>=0 and pl:geo+=1;cum[i]+=L;continue
    anchor[i]=min(metrics18(q,o)[:2]);cum[i]=0.
    if L is not None and anchor[i]-L>=0 and pl:geo+=1;cum[i]+=L;continue
    good,num,detail=verify_interval(q,q1,o);truth('continuous_geometry',good);geo+=num
    if not good:fails.append(dict(phase=p0['name'],k=h['k'],seat=i,detail=detail))
    anchor[i]=min(metrics18(q1,o)[:2]);cum[i]=0.
   q,v=q1,v1
 truth('endpoint_exact',np.array_equal(q,r['endpoint']) and np.array_equal(v,r['velocity']))
 out=dict(n=n,case=case,checks=len(checks),passes=sum(checks),failed=fails,worst=worst,continuous_geometry_intervals=geo,continuous_geometry_pass=not any(x.get('label')=='continuous_geometry' or 'detail' in x for x in fails),strict_full_pass=all(checks) and r['completed'] and r['hold_pass'] and r['terminal_pass'])
 (OUT18/f'AUDIT-{case}-{n}.json').write_text(json.dumps(out,indent=2,default=lambda x:x.item())+'\n');print(n,case,out['passes'],out['checks'],geo,out['strict_full_pass'],fails[:5],flush=True)
if __name__=='__main__':audit(int(sys.argv[1]),sys.argv[2])
