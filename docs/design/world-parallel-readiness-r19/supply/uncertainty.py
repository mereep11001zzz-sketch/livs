from face_model import *
rows=[];bad=[]
for name,z in fixtures().items():
 for f in physical_faces(name,z):
  if f['amplitude_m']==0:continue
  for n in (2,4,8,16):
   t,v=samples(f,n)
   for error in (.01,.05):
    # Synthetic alternating exact bound; no real instrument accuracy assumed.
    obs=v+error*np.where(np.arange(len(v))%2==0,1.,-1.);m=(np.arange(n*16)+.5)/(n*16);d=1/(2*n*16);G=2*np.pi*f['amplitude_m']
    dist=abs(t[:,None]-m)+d
    lo=np.max(obs[:,None]-error-G*dist,axis=0);hi=np.min(obs[:,None]+error+G*dist,axis=0)
    assert np.all(lo<=hi+1e-12)
    covered=True
    for i,x in enumerate(m):
     tr=profile(f,np.linspace(x-d,x+d,17));covered &= tr.min()>=lo[i]-1e-12 and tr.max()<=hi[i]+1e-12
    assert covered
    ha=f['base_m']+.2;hb=f['base_m']+.05;ref=exact_flow(f,ha,hb);w=np.full(len(m),1/len(m))
    qlo=flow(ha,hb,hi,w);qhi=flow(ha,hb,lo,w);assert qlo-1e-9<=ref<=qhi+1e-9
    rows.append(dict(case=name,face_id=f['face_id'],segments=n,synthetic_abs_measurement_error_m=error,synthetic_max_gradient=G,known_q_m3_s=ref,lower_q_m3_s=qlo,upper_q_m3_s=qhi,true_profile_covered=True,actual_instrument_bound_known=False,actual_qualified=False))
    # Neglecting nonzero measurement error is not authorized: at observation values known profile escapes assumed exact sample.
    if n==2:bad.append(dict(case=name,face_id=f['face_id'],synthetic_actual_error_m=error,assumed_error_m=0.,known_anchor_mismatch_m=float(abs(obs-v).max()),false_exact_measurement_denied=True))
write('SYNTHETIC-NOISY-FACE-BOUNDS.tsv',rows);write('FALSE-EXACT-FACE-NEGATIVE.tsv',bad)
