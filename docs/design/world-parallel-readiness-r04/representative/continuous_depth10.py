import evaluate as E, numpy as np, math,json
from pathlib import Path
D=Path(__file__).parent; E.EPS=.001
def exact_space(st,obs):
 # Each tapered line of balls is continuous along its axis. distance-to-AABB-r(t) convex.
 # Ternary bracketing provides an enclosing interval; lower bound from variable-radius Lipschitz.
 aa=np.array([p[0] for _,p,r in st['segments']])[:,None,:];bb=np.array([p[-1] for _,p,r in st['segments']])[:,None,:]
 r0=np.array([r[0] for _,p,r in st['segments']])[:,None];r1=np.array([r[-1] for _,p,r in st['segments']])[:,None]
 lo=np.array([l for n,l,h in obs])[None,:,:];hi=np.array([h for n,l,h in obs])[None,:,:]
 def val(t):
  p=aa+(bb-aa)*t[:,:,None];diff=np.maximum(np.maximum(lo-p,p-hi),0)
  return np.linalg.norm(diff,axis=2)-(r0+(r1-r0)*t)
 a=np.zeros((len(aa),lo.shape[1]));b=a+1
 for i in range(36):
  c=(2*a+b)/3;d=(a+2*b)/3;left=val(c)<=val(d);a=np.where(left,a,c);b=np.where(left,d,b)
 upper=np.minimum(np.minimum(val((a+b)/2),val(np.zeros_like(a))),val(np.ones_like(a)))
 lower=upper-(b-a)*(np.linalg.norm(bb-aa,axis=2)+abs(r1-r0))
 i,j=np.unravel_index(np.argmin(lower),lower.shape)
 footbad=[]
 for l2,h2 in st['feet']:
  for n,l,h in obs:
   if np.min(np.minimum(h,h2)-np.maximum(l,l2))>.001:footbad.append(n)
 return float(lower.min()),float(upper.min()),st['segments'][i][0]+':'+obs[j][0],footbad
def motion_bound(H0,H1,A,l1,l2,torso,tilt,power,a,b):
 V=np.linalg.norm(H1-H0)
 HA=H0-A;dH=H1-H0
 ts=np.clip(-np.dot(HA,dH)/max(1e-30,np.dot(dH,dH)),a,b)
 ds=[np.linalg.norm(HA+dH*t) for t in [a,b,ts]]
 mn,mx=min(ds),max(ds)
 C=l1*l1-l2*l2
 amin=.5*(mn+C/mn);amax=.5*(mx+C/mx)
 # derivative norm over d range, conservative maximum absolute a via crude triangle bound
 av=.5*(mx+abs(C)/mn);ad=.5*(1+abs(C)/mn**2)
 # a(d) extrema endpoints and possible stationary point
 ab=max(abs(amin),abs(amax))
 if C>0 and mn<=math.sqrt(C)<=mx:ab=max(ab,math.sqrt(C))
 hmin=math.sqrt(max(0,l1*l1-ab*ab))
 if hmin<=0:return float('inf')
 Kspeed=V*(1+ad+ab*ad/hmin+(ab+l1)/mn)
 if power<1 and b==1:Qchange=2*torso*tilt*(1-a)**power/(b-a)
 else:Qchange=torso*tilt*power*(max(1e-30,1-(b if power<1 else a))**(power-1))
 return float(max(V,Kspeed,V+Qchange))
def certify(v,s,p,pa,obs,seq,power):
 H=np.array(seq[0]['joints']['H']);A=np.array(seq[0]['joints']['A']);end=np.array(seq[-1]['joints']['H']);tilt=math.radians(seq[0]['tilt_deg'])
 cache={}
 def eval_t(t):
  if t not in cache:
   st=E.state((1-t)*H+t*end,A,tilt*(1-t)**power,p,pa)
   if st is None:return -1,-1,'IK',False,-100
   l,u,k,f=exact_space(st,obs);su=E.support(st,obs,s['seat_id'],pa,False);cache[t]=(l,u,k,len(su['foot'])==2 and su['stable'] and not f,float(su['margin_m']) if su['margin_m'] is not None else -100)
  return cache[t]
 bad=[];uncertain=[];cert=0;lower_best=1
 for a,b in zip(np.linspace(0,1,161)[:-1],np.linspace(0,1,161)[1:]):
  stack=[(float(a),float(b),0)]
  while stack:
   a,b,i=stack.pop();m=(a+b)/2;r=eval_t(m);L=motion_bound(H,end,A,pa['l1'],pa['l2'],pa['torso'],tilt,power,a,b);bound=r[0]-L*(b-a)/2
   if r[1]<-.001 or not r[3]:bad.append([m,r]);break
   if bound>=-.001 and r[4]-L*(b-a)/2>=-.001:cert+=1;lower_best=min(lower_best,bound);continue
   if i>=10:uncertain.append([a,b,bound,r[1],r[2]]);continue
   stack.extend([(a,m,i+1),(m,b,i+1)])
  if bad:break
 return {'status':'CONTINUOUS_PROXY_PASS' if not bad and not uncertain else 'CONTINUOUS_PROXY_FAIL' if bad else 'UNRESOLVED_BOUND','certified_intervals':cert,'evaluations':len(cache),'bad':bad,'uncertain_count':len(uncertain),'first_uncertain':uncertain[:10],'min_certified_lower_m':lower_best if cert else None}
def main():
 rows=[];old=json.loads((D/'r03-motion-results.json').read_text());new=json.loads((D/'strict-refined-results.json').read_text())
 for v in E.X['variants']:
  for s in v['seats']:
   rr=next(z for z in old['rows'] if z['seat']==s['seat_id']);newr=next(z for z in new['rows'] if z['seat']==s['seat_id']);child=s['settings']['footrest']>0;q=rr['shift25_footrest_counterfactual'] if child else rr['unchanged_footrest'];p=E.P[rr['profile']];pa=E.params(p);pa['taper']=.65;obs=E.frame(v,s,.35)[2]
   if child:obs=[(n,l-[.25,0,0],h-[.25,0,0]) if n=='footrest' else (n,l,h) for n,l,h in obs]
   checks=[]
   for kind,z in [('R03',q),('R04',newr['result'])]:
    if not z.get('samples'):checks.append({'kind':kind,'status':'NO_CANDIDATE'});continue
    results=[]
    for r in z['samples']:
     st=E.state(np.array(r['joints']['H']),np.array(r['joints']['A']),math.radians(r['tilt_deg']),p,pa);l,u,k,footbad=exact_space(st,obs)
     results.append({'fraction':r['fraction'],'lower_m':l,'upper_m':u,'pair':k,'sampled_r03_m':r['min_clearance_m'],'footbad':footbad})
    mn=min(x['lower_m'] for x in results); rec={'kind':kind,'status':'SPATIAL_STRICT_PASS' if mn>=-.001 and not any(x['footbad'] for x in results) else 'SPATIAL_STRICT_FAIL','min_lower_m':mn,'samples':results}
    if rec['status']=='SPATIAL_STRICT_PASS':rec['time']=certify(v,s,p,pa,obs,z['samples'],z['power'])
    checks.append(rec)
   rows.append({'seat':s['seat_id'],'profile':rr['profile'],'child_shift25':child,'results':checks});print(s['seat_id'],[(x['kind'],x['status'],x.get('time',{}).get('status')) for x in checks],flush=True)
 (D/'continuous-initial-depth10.json').write_text(json.dumps({'scope':'1mm continuous tapered proxy line spatial bounds and conservative adaptive rise-time bounds; no dynamics','rows':rows},indent=2)+'\n')
if __name__=='__main__':main()
