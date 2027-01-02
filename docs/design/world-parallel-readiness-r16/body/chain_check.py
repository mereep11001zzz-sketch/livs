import pathlib,json,numpy as np,hashlib
D=pathlib.Path(__file__).parent
def dwell(ph,n):
 return [h for h in ph['history'] if (1-(h['k']+1)/n)*ph['duration_s']<=.5]
def balanced(ph,n):
 dw=dwell(ph,n);return bool(ph['completed'] and ph['active_samples']==[n,n] and min(len(dw),n)>0 and max(np.max(abs(np.array(h['v']))) for h in dw)<=.001 and all(min(h['normal_force_N'])>=.4*32*9.81 and max(h['normal_force_N'])<=.6*32*9.81 for h in dw))
rows=[]
for n in (120,240,480):
 P=D/f'R16-robust-step-{n}.json';Q=D/f'R16-reciprocal-{n}.json';H=D/f'R16-robust-rise-{n}.json'
 if not P.exists():continue
 a=json.load(open(P));p0=json.load(open(D.parents[1]/'parallel-r15/body'/f'R15-anchor-{n}.json'));b=json.load(open(Q)) if Q.exists() else None;rise=json.load(open(H)) if H.exists() else None
 audit=lambda c: D.joinpath(f'AUDIT-{c}-{n}.json').exists() and (lambda z:z['checks']==z['passes'] and z['geometry']['pass_'])(json.load(open(D/f'AUDIT-{c}-{n}.json')))
 def eq(x,y):return np.array_equal(np.array(x),np.array(y))
 links=eq(a['initial_q'],p0['endpoint']) and eq(a['initial_v'],p0['velocity'])
 def track(r,foot):
  if r is None:return None
  j=6 if foot=='old' else 3;side='old-side' if foot=='old' else 'new-side';ph=next((p for p in r['phases'] if p['name']==side),None);last=r['phases'][-1];ev=r['events'];release=next((x for x in ev if x['foot']==foot and x['type']=='release'),None);land=next((x for x in ev if x['foot']==foot and x['type']=='activation'),None)
  dw=dwell(last,n);normal=dw[-1]['normal_force_N'] if dw else None
  gapmin=min(h['q'][j+1]-.04 for h in ph['history']) if ph and ph['history'] else None
  displacement=r['endpoint'][j+2]-r['initial_q'][j+2]
  checks=dict(route_complete=r['completed'],terminal_balanced=r['balanced_terminal_pass'] and balanced(last,n),contact_release=release is not None,contact_recontact=land is not None,continuous_swing_clear=ph is not None and ph['completed'] and ph['active_samples'][0 if foot=='new' else 1]==0 and gapmin>=.020,lateral_displacement_0p10m=abs(displacement-.10)<=.0001,zero_position_reset=all(e['position_reset_m']==0 for e in ev),independent_audit=audit(r['case']))
  return dict(pass_=all(checks.values()),checks=checks,moving_foot=foot,side_displacement_m=displacement,min_side_clearance_m=gapmin,release=release,land=land,terminal_q=r['endpoint'],terminal_speed_m_s=float(np.max(abs(np.array(r['velocity'])))),dwell_speed_m_s=float(max(np.max(abs(np.array(h['v']))) for h in dw)) if dw else None,terminal_force_N=normal,fallbacks=sum(h.get('fallback_min_relative_force',False) for p in r['phases'] for h in p['history']))
 ta=track(a,'old');tb=track(b,'new')
 balance=next((p for p in a['phases'] if p['name']=='balance-hold'),None)
 priorlink=links and (b is not None and eq(b['initial_q'],a['endpoint']) and eq(b['initial_v'],a['velocity']) and b['prior_sha256']==hashlib.sha256(P.read_bytes()).hexdigest())
 rows.append(dict(n=n,first_step=ta,reciprocal_step=tb,initial_equalized=bool(balance and balanced(balance,n)),rise_limited_pass=bool(rise and rise['balanced_terminal_pass'] and audit('robust-rise')),exact_R15_link=links,exact_reciprocal_link=priorlink,initial_q=a['initial_q']))
for key in ('first_step','reciprocal_step'):
 ref=next((r[key] for r in rows if r['n']==480),None)
 for x in rows:
  if x[key]:x[key]['delta_to_480_m']=float(np.max(abs(np.array(x[key]['terminal_q'])-np.array(ref['terminal_q'])))) if ref else None
def converged(key):
 if len(rows)!=3 or not all(x[key] and x[key]['pass_'] and x[key]['delta_to_480_m'] is not None and x[key]['delta_to_480_m']<=.0001 for x in rows):return False
 for e in ('release','land'):
  t=[x[key][e]['time_s'] for x in rows]
  if max(t)-min(t)>.05:return False
 return True
S=dict(results=rows,one_step_convergence=converged('first_step'),two_step_convergence=converged('first_step') and converged('reciprocal_step') and all(x['exact_reciprocal_link'] for x in rows),actual_body_actions=0,actual_same_Liv_physical_contact=0,production_authorization=False)
(D/'R16-CHAIN-CHECK.json').write_text(json.dumps(S,indent=2)+'\n');print('chain',S['one_step_convergence'],S['two_step_convergence'],[(x['n'],x['first_step']['pass_'],x['reciprocal_step']['pass_'] if x['reciprocal_step'] else None,x['initial_equalized'],x['rise_limited_pass']) for x in rows])
