import evaluate as E,numpy as np,math,json,pathlib,itertools
D=pathlib.Path(__file__).parent; OLD=json.loads((D/'r02-results.json').read_text()); B=json.loads((D/'r02-bridge-results.json').read_text())
def check(st,obs,s,pa,seat):
 if st is None:return False,None,None,None
 h,c=E.collision(st,obs); su=E.support(st,obs,s['seat_id'],pa,seat)
 return not h and len(su['foot'])==2 and su['stable'] and (not seat or 'seat' in su['links']),h,c,su
def pack(t,st,obs,s,pa,seat):
 ok,h,c,su=check(st,obs,s,pa,seat)
 return {'fraction':t,'status':'PASS' if ok else 'FAIL','collision':h,'min_clearance_m':c,'support':su,'seat_contact_required':seat,'joints':{k:st[k].tolist() for k in ('H','K','A','Q','com')} if st else None,'tilt_deg':float(math.degrees(st['tilt'])) if st else None}
def eval_path(H,A,tilt,p,pa,obs,s,power=1.0,n=81):
 end=np.array([A[0],A[1]+pa['l1']+pa['l2']-.015])
 out=[]
 for t in np.linspace(0,1,n):
  h=(1-t)*H+t*end
  st=E.state(h,A,tilt*(1-t)**power,p,pa)
  r=pack(float(t),st,obs,s,pa,t==0)
  out.append(r)
  if r['status']=='FAIL' and n==11:break
 return out
def solve(v,s,child_move=False,shift=.35):
 p=E.P[s['hypothetical_profile_id']];pa=E.params(p);pa['taper']=.65
 o,b,obs=E.frame(v,s,.35)
 if child_move:
  obs=[(n,l-np.array([shift,0,0]),h-np.array([shift,0,0])) if n=='footrest' else (n,l,h) for n,l,h in obs]
 sh=s['settings']['seat'];dep=s['settings']['depth'];r=pa['r'];foot=s['settings']['footrest'] if child_move else 0
 candidates=[]
 for hx in np.linspace(r+.02,dep-r,19):
  positions=np.linspace(dep-.20,dep+.23,35) if not child_move else [float((l[0]+h[0])/2-pa['foot_l']/4) for n,l,h in obs if n=='footrest']
  for ax in positions:
   H=np.array([hx,sh+r]);A=np.array([ax,foot+pa['ankle']])
   for angle in ([70,65,60,55,50,45,40,35] if child_move else [55,52.5,50,47.5,45,40,35]):
    tilt=math.radians(angle);st=E.state(H,A,tilt,p,pa)
    if st is None:continue
    if not check(st,obs,s,pa,True)[0] or not check(st,obs,s,pa,False)[0]:continue
    su=E.support(st,obs,s['seat_id'],pa,False);candidates.append((su['margin_m'],H,A,tilt))
 candidates.sort(key=lambda x:x[0],reverse=True)
 best=None;trials=0
 for margin,H,A,tilt in candidates:
  for power in [1,.5,1.5,2,.25,3]:
   trials+=1;coarse=eval_path(H,A,tilt,p,pa,obs,s,power,11)
   if len(coarse)!=11 or any(x['status']!='PASS' for x in coarse):continue
   hi=eval_path(H,A,tilt,p,pa,obs,s,power,161)
   if best is None or sum(x['status']=='FAIL' for x in hi)<sum(x['status']=='FAIL' for x in best[1]):best=(power,hi,H,A,tilt)
   if all(r['status']=='PASS' for r in hi):break
  if best is not None and all(r['status']=='PASS' for r in best[1]):break
 if best is None:return {'status':'NO_PASSING_COARSE_PATH','initial_candidates':len(candidates),'trials':trials,'footrest_moved':child_move,'footrest_shift_m':shift if child_move else 0}
 power,seq,H,A,tilt=best
 # same selected pose: block knee, remove platform, lift seat, COM without torso lean
 start=E.state(H,A,tilt,p,pa); k=start['K']; block=np.array([k[0],k[1],-pa['lat']]);delta=np.array([.02,.02,.02]);negobs=obs+[('injected_blocker',block-delta,block+delta)]
 controls=[{'name':'knee blocker','expected':False,'actual':check(start,negobs,s,pa,True)[0]}, {'name':'footrest removed','expected':not child_move,'actual':check(start,[x for x in obs if x[0]!='footrest'],s,pa,True)[0]}, {'name':'seat raised 70mm','expected':False,'actual':check(start,[(n,l+[0,.07,0],h+[0,.07,0]) if n==s['seat_id']+'/seat' else (n,l,h) for n,l,h in obs],s,pa,True)[0]}]
 # Geometry-only pre-lean from selected upright pose, and seated sliding screen from original pulled posture.
 pre=[]
 for f in np.linspace(0,1,81):
  q=E.state(H,A,tilt*f,p,pa);pre.append(pack(float(f),q,obs,s,pa,True))
 reposition=[]
 if not child_move and s['settings']['footrest']==0:
  before=next(row['pulled'] for row in OLD['assigned_trajectories'] if row['seat']==s['seat_id'])
  h0=np.array(before['joints']['H']);a0=np.array(before['joints']['A'])
  for f in np.linspace(0,1,81):
   q=E.state(h0*(1-f)+H*f,a0*(1-f)+A*f,0,p,pa);reposition.append(pack(float(f),q,obs,s,pa,True))
 ck=lambda r:r['actual']==r['expected']
 return {'status':'SAMPLED_PROXY_PASS' if all(r['status']=='PASS' for r in seq) else 'FINE_PATH_FAIL','initial_candidates':len(candidates),'trials':trials,'footrest_moved':child_move,'footrest_shift_m':shift if child_move else 0,'samples':seq,'power':power,'prelean_samples':pre,'seated_reposition_samples':reposition,'controls':[{**x,'pass':ck(x)} for x in controls],'min_foot_margin_m':min(E.support(E.state(np.array(r['joints']['H']),A,math.radians(r['tilt_deg']),p,pa),obs,s['seat_id'],pa,False)['margin_m'] for r in seq if r['joints'])}
def main():
 rows=[]
 for v in E.X['variants']:
  for s in v['seats']:
   old=next(r for r in OLD['assigned_trajectories'] if r['seat']==s['seat_id'])
   a=solve(v,s);row={'seat':s['seat_id'],'profile':s['hypothetical_profile_id'],'original_R02_invalid':old['transfer_pulled']['invalid_sample_count'],'unchanged_footrest':a}
   print(row['seat'],a['status'],a['initial_candidates'],flush=True)
   if s['settings']['footrest']>0:
    row['moved_footrest_counterfactual']=solve(v,s,True);row['shift25_footrest_counterfactual']=solve(v,s,True,.25);print('moved',row['moved_footrest_counterfactual']['status'],'shift25',row['shift25_footrest_counterfactual']['status'],flush=True)
   rows.append(row)
 (D/'motion-results.json').write_text(json.dumps({'scope':'kinematic proxy sampled fixed-foot, candidate geometry; not physical dynamics nor access to initial seated pose','rows':rows},indent=2,default=lambda x:x.item() if isinstance(x,np.generic) else x.tolist())+'\n')
if __name__=='__main__':main()
