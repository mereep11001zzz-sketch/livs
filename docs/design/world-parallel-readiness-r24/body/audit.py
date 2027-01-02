from model import *
import ast,sys
P7=O24.parents[1]/'parallel-r07/representative/run.py';M7=json.load(open(P7.parent.parent/'PUBLICATION-MANIFEST.json'));sha=hashlib.sha256(P7.read_bytes()).hexdigest();assert sha==next(x['sha256'] for x in M7['files'] if x['path']=='representative/run.py')==hashlib.sha256((P7.parent.parent/'readback/restored/representative/run.py').read_bytes()).hexdigest();fn=next(x for x in ast.parse(P7.read_text()).body if isinstance(x,ast.FunctionDef) and x.name=='speed_bounds');exec(compile(ast.Module(body=[fn],type_ignores=[]),'locked-R07','exec'))
def bound(a,b):
 bs=[];d=b-a;h=np.linalg.norm(d[:3])
 for j,z in [(6,pa['lat']),(3,-pa['lat'])]:
  rb=speed_bounds(a[:3]+[0,0,z],b[:3]+[0,0,z],a[j:j+3],b[j:j+3],pa)
  if rb is None:return None
  bs.append(rb[0])
 for leg in (0,1):
  i=9+2*leg;arm=h+ARM_L[0]*abs(d[i])+ARM_L[1]*abs(d[i]+d[i+1]);bs.append(arm+(np.linalg.norm(HAND_OFF)+np.linalg.norm(HAND_HALF))*(abs(d[13])+abs(d[14])) if leg==0 else arm)
 return max(*bs,h,float(np.linalg.norm(d[3:6])),float(np.linalg.norm(d[6:9])))
def metrics(q,o):
 st=state15(q);lo,up,pair,fb=Q4.exact_space(st,o);margin=1e9
 for a,b in st['feet']:
  for _,c,d in o:margin=min(margin,.001-float(np.min(np.minimum(b,d)-np.maximum(a,c))))
 return float(lo+.001),float(margin),pair,fb
def plane(a,b,fix):
 d=b-a;mid=palm15((a+b)/2)[2];L=float(np.linalg.norm(d[:3])+ARM_L[0]*abs(d[9])+ARM_L[1]*abs(d[9]+d[10])+(np.linalg.norm(HAND_OFF)+np.linalg.norm(HAND_HALF))*(abs(d[13])+abs(d[14])))
 possible=mid[:,0].max()+L/2>=fix["x_bounds"][0] and mid[:,0].min()-L/2<=fix["x_bounds"][1] and mid[:,2].max()+L/2>=fix["z_bounds"][0] and mid[:,2].min()-L/2<=fix["z_bounds"][1]
 curve=ARM_L[0]*d[9]**2+ARM_L[1]*(d[9]+d[10])**2+(np.linalg.norm(HAND_OFF)+np.linalg.norm(HAND_HALF))*(abs(d[13])+abs(d[14]))**2
 lower=min(palm15(a)[2][:,1].min(),palm15(b)[2][:,1].min())-fix["height"]-curve/8
 return (not possible or lower>=-1e-6),lower
def interval(a,b,o,fix):
 stack=[(a,b,0)];n=0
 while stack:
  lo,hi,dep=stack.pop();L=bound(lo,hi);m=metrics((lo+hi)/2,o);pl,pb=plane(lo,hi,fix)
  if L is None or min(m[:2])< -1e-9 or m[3]:return False,n
  if min(m[:2])>=L/2 and pl:n+=1;continue
  if dep>=15:return False,n
  mid=(lo+hi)/2;stack.extend([(lo,mid,dep+1),(mid,hi,dep+1)])
 return True,n
def audit(n,case):
 r=json.load(open(O24/f'R24-{case}-{n}.json'));fix=fixture24();obs=fix['obstacles'];q=np.array(r['initial_q']);v=np.array(r['initial_v']);checks=[];fails=[];w={};geo=0;cache={}
 def ck(name,val,lim):
  ok=bool(val<=lim);checks.append(ok);w[name]=max(float(val),w.get(name,0.))
  if not ok:fails.append(dict(name=name,val=float(val),lim=lim))
 ck('exact initial q',np.max(abs(q-END23[n]['endpoint'])),0);ck('exact initial v',np.max(abs(v-END23[n]['velocity'])),0)
 for ph in r['phases']:
  dt=ph['duration_s']/n
  for h in ph['history']:
   fix=fixture24(h['table_dx_m'],h['table_next_dx_m']);q1=np.array(h['q']);v1=np.array(h['v']);fc=np.array(h['corner_forces']);P=np.array(h['corner_points']);F=np.array(h['net_force']);N=np.array(h['net_moment']);L=bound(q,q1);pl,pb=plane(q,q1,fix);c=palm15(q)[0];wr=arm_kin(q[:13],0)[2]
   ck('integration',np.max(abs(q1-q-dt*v1)),1e-12);ck('force',np.max(abs(fc.sum(0)-F)),1e-5);ck('moment',np.max(abs(np.cross(P,fc).sum(0)-N)),1e-5);ck('per contact forces',np.max(abs(fc.reshape(3,4,3).sum(1)-h['forces'])),1e-5);ck('friction',max(0,np.max(abs(fc[:,[0,2]]).sum(1)-.4*fc[:,1])),1e-5);ck('normal',max(0,-fc[:,1].min()),1e-8);ck('forward',h['forward_residual'],1e-6);ck('internal',np.max(np.abs(h['internal_force'])),1e-8);ck('translation corrections',np.max(abs(np.array(h['correction'][:6]))),20+1e-9);ck('angular corrections',np.max(abs(np.array(h['correction'][6:]))),3+1e-9);ck('tangent work',h['tangent_work'],1e-8)
   tau=np.cross(P[8:]-wr,fc[8:]).sum(0);ck('real wrist moment',abs(tau[2]-h['palm_contact_generalized_wrist_Nm']),1e-6);ck('real roll moment',abs(tau@rz(q[13])[:,0]-h['roll_contact_torque_Nm']),1e-6);ck('normal cap',max(0,fc[8:,1].sum()-h['active_cap_N']),1e-6);actual=palm15(q1)[3][r['edge_target'][0]];ck('recorded point',np.max(abs(actual-h['actual_corner_point_m'])),1e-12);ck('alignment ledger',abs(np.max(abs((actual-np.array(r['target_point_m'])-np.array([h['table_next_dx_m'],0,0]))[[0,2]]))-h['alignment_error_xz_m']),1e-12)
   if h['active']:
    if ph['name'].startswith('hold') and h['k']>=n-max(1,int(n*.5/ph['duration_s'])):ck('fixed world target alignment',h['alignment_error_xz_m'],.001)
    ids=h['mode'];ck('active edge actual gap',np.max(abs(palm15(q1)[3][ids,1]-fix['height'])),1e-10);ck('actual edge tangent drift',np.max(abs((palm15(q1)[3][ids]-palm15(q)[3][ids]-np.array([fix['delta'],0,0]))[:,[0,2]])),1e-9);ck('inactive corner force',np.max(abs(fc[8+np.array([j for j in range(4) if j not in ids])])),1e-8)
   if h['k'] in (0,n//2,len(ph['history'])-1):
    MM,bb,dd=dyn15(q,v);ff,nn,_=net(dd,(v1-v)/dt);ck('independent force',np.max(abs(ff-F)),1e-5);ck('independent moment',np.max(abs(nn-N)),1e-5)
   # Exact relative translation separates moving stage from fixed furniture.
   for i,o in enumerate(obs):
    fixed=[x for x in o if not x[0].startswith('table/')]
    stage=[x for x in o if x[0].startswith('table/')]
    for part in ('static','stage'):
     aa=q.copy();bb=q1.copy()
     if part=='stage':
      aa[:9:3]-=h['table_dx_m'];bb[:9:3]-=h['table_next_dx_m'];pieces=stage;F=fixture24()
     else:
      pieces=fixed;F=fixture24(100.)
     key=(i,part);delta=bound(aa,bb);pl,_=plane(aa,bb,F);margin,spent=cache.get(key,(-1.,0.))
     if delta is not None and pl and margin-spent-delta>=0:
      ok,num=True,1;cache[key]=(margin,spent+delta)
     else:
      ma=metrics(aa,pieces);margin=min(ma[:2])
      if delta is not None and pl and not ma[3] and margin-delta>=0:
       ok,num=True,1;cache[key]=(margin,delta)
      else:
       ok,num=interval(aa,bb,pieces,F);mb=metrics(bb,pieces);cache[key]=(min(mb[:2]) if not mb[3] else -1.,0.)
     ck('continuous '+part+' geometry',int(not ok),0);geo+=num
   q,v=q1,v1
 ck('endpoint',np.max(abs(q-r['endpoint'])),0)
 if r['completed'] and r['phases'] and r['phases'][-1]['name']=='terminal':
  dwell=r['phases'][-1]['history'][-max(1,int(n*.5/2.4)):];ck('strict terminal 15mm clearance',max(0,.015-min(h['actual_gap_min_m'] for h in dwell)),0)
 A=dict(n=n,case=case,checks=len(checks),passes=sum(checks),failed=fails,worst=w,continuous_intervals=geo,strict_full_pass=all(checks) and r['completed'] and r['hold_pass'] and r['terminal_pass'])
 (O24/f'AUDIT-{case}-{n}.json').write_text(json.dumps(A,indent=2)+'\n');print(n,case,A['passes'],A['checks'],geo,A['strict_full_pass'],fails[:4])
if __name__=='__main__':audit(int(sys.argv[1]),sys.argv[2])
