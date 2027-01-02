import pathlib,json,numpy as np,hashlib
D=pathlib.Path(__file__).parent;rows=[]
for n in [120,240,480]:
 fs=[D/f'R15-near-load-{n}.json',D/f'R15-release-320-{n}.json',D/f'R15-anchor-{n}.json']
 if not all(f.exists() for f in fs):continue
 a,b,c=[json.load(open(f)) for f in fs];tr=next(x for x in a['phases'] if x['name']=='transfer')
 prior=json.load(open(D.parents[1]/'parallel-r14/body'/f'R14-NORMALIZED-{n}.json'))
 same=lambda x,y:np.array_equal(np.asarray(x),np.asarray(y))
 links=[same(prior['endpoint'],a['initial_q']),same(prior['velocity'],a['initial_v']),same(tr['endpoint'],b['initial_q']),same(tr['velocity'],b['initial_v']),same(b['endpoint'],c['initial_q']),same(b['velocity'],c['initial_v']),b['prior_sha256']==hashlib.sha256(fs[0].read_bytes()).hexdigest(),c['prior_sha256']==hashlib.sha256(fs[1].read_bytes()).hexdigest()]
 phases=[]
 for ph in a['phases']:
  phases.append(ph)
  if ph['name']=='transfer':break
 phases+=b['phases']+c['phases'];last=phases[-1];dw=[h for h in last['history'] if (1-(h['k']+1)/n)*last['duration_s']<=.5];old_release=[e for e in b['events'] if e['foot']=='old' and e['type']=='release'];old_floor=[e for e in c['events'] if e['foot']=='old' and e['type']=='activation'];terminal_q=np.array(c['endpoint']);terminal_v=np.array(c['velocity']);audits=[D/f'AUDIT-{z}-{n}.json' for z in ['near-load','release-320','anchor']];geo=all(x.exists() and json.load(open(x))['geometry']['pass_'] and json.load(open(x))['checks']==json.load(open(x))['passes'] for x in audits)
 checks=dict(exact_links=all(links),all_phases_complete=all(p['completed'] for p in phases),old_release=bool(old_release),old_floor=bool(old_floor),strict_terminal=c['terminal_hold_pass'],both_floor=bool(abs(terminal_q[4]-.04)<1e-6 and abs(terminal_q[7]-.04)<1e-6),old_off_platform=bool(terminal_q[6]-.05>=.65),dwell_stop=bool(max(np.max(abs(np.array(h['v']))) for h in dw)<=.001),all_audits=geo)
 rows.append(dict(steps=n,pass_=all(checks.values()),checks=checks,physical_seconds=sum(p['duration_s'] for p in phases),actual_accepted_steps=sum(p['accepted_steps'] for p in phases),old_release_event=old_release,old_floor_event=old_floor,terminal_q=c['endpoint'],terminal_speed_m_s=float(np.max(abs(terminal_v))),dwell_max_speed_m_s=float(max(np.max(abs(np.array(h['v']))) for h in dw)),final_normal_force_N=dw[-1]['normal_force_N']))
for r in rows:
 r['endpoint_delta_to_480_m']=float(np.max(abs(np.array(r['terminal_q'])-np.array(rows[-1]['terminal_q'])))) if rows[-1]['steps']==480 else None
# Convergence criterion: independently selected precision 0.1 mm position, 1mm/s speed and 0.05s event difference once 3 n are present.
converged=len(rows)==3 and all(r['pass_'] and r['endpoint_delta_to_480_m']<=1e-4 and r['terminal_speed_m_s']<=.001 for r in rows)
if converged:
 for ev in ['old_release_event','old_floor_event']:
  times=[r[ev][0]['time_s'] for r in rows];converged &=max(times)-min(times)<=.05
S=dict(results=rows,convergence_pass=bool(converged),actual_body_actions=0,production_authorization=False)
(D/'R15-CHAIN-CHECK.json').write_text(json.dumps(S,indent=2)+'\n')
print(json.dumps(S,indent=2))
