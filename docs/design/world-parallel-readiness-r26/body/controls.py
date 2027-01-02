from event import *
rows=[]
# Independently closed-form one dimensional normal impulse; frictionless and stationary wall, restitution 0.
for m,u in [(2.,-3.),(2.,3.),(.04,-.0065),(1.,0.)]:
 J=max(0.,-m*u);v=u+J/m;dK=.5*m*(v*v-u*u);expected=-.5*m*u*u if u<0 else 0.
 rows.append(dict(mass_kg=m,pre_m_s=u,impulse_Ns=J,post_m_s=v,deltaK_J=dK,expected_J=expected,pass_=abs(dK-expected)<=1e-12 and v>=0 and J>=0))
# Real R25 event geometry with separating velocity reflected about the passive projected state; active palm must be rejected.
for n in (120,240,480):
 r=json.load(open(O26/f'R26-EVENT-{n}.json'));s=r['source'];e=r['event'];q=np.array(e['q']);v=np.array(e['v_minus']);p=np.array(e['stick']['chosen']['v_plus']);vs=2*p-v
 M,b,d=dyn15(q,vs);P,J,_,_=contact20(q,d,fixture24(s['dx']));normal=float(J[25+3*s['edge']]@vs);a=impact(s,q,vs,'stick')
 rows.append(dict(n=n,separating_normal_m_s=normal,forced_active_solution_exists=a['chosen'] is not None,zero_impulse_admissible=normal>=0,pass_=bool(normal>0 and a['chosen'] is None),rejected_candidates=a['candidates']))
(O26/'R26-CONTROLS.json').write_text(json.dumps(rows,indent=2,default=lambda x:x.item())+'\n');print([(x.get('n'),x['pass_']) for x in rows],flush=True)
