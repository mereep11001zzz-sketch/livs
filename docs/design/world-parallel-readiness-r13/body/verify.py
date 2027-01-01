import pathlib,json,hashlib,numpy as np
D=pathlib.Path(__file__).resolve().parent;B=D.parents[1];R=json.load(open(D/'R13-CANDIDATES.json')) if (D/'R13-CANDIDATES.json').exists() else dict(scope='partial checkpoint',diagnosis=json.load(open(D/'R13-SOLE-DIAGNOSIS.json'))['diagnosis'],results=[],actual_body_actions=0,actual_action_time_measured=False,production_authorization=False);C=json.load(open(D/'R13-CENTER-CONTROL.json')) if (D/'R13-CENTER-CONTROL.json').exists() else dict(results=[]);A=json.load(open(D/'R13-CONTROLS.json'));G=json.load(open(D/'CENTER-CANDIDATES.json'));L=json.load(open(D/'SOURCE-LOCK.json'));I=json.load(open(D/'R13-ISOLATED-RELEASE.json')) if (D/'R13-ISOLATED-RELEASE.json').exists() else dict(results=[]);T=json.load(open(D/'R13-CENTERED-FIXTURE.json')) if (D/'R13-CENTERED-FIXTURE.json').exists() else (lambda d:dict(initial_q=d['initial_q'],initial_v=d['initial_v'],results=[d['result']]))(json.load(open(D/'R13-FIXTURE-CHECKPOINT.json'))) if (D/'R13-FIXTURE-CHECKPOINT.json').exists() else dict(results=[]);W=json.load(open(D/'R13-FORWARD-FIXTURE.json')) if (D/'R13-FORWARD-FIXTURE.json').exists() else (lambda ds:dict(initial_q=ds[0]['initial_q'],initial_v=ds[0]['initial_v'],results=[d['result'] for d in ds]))([json.load(open(f)) for f in sorted(D.glob('R13-FORWARD-[0-9]*.json'))]) if list(D.glob('R13-FORWARD-[0-9]*.json')) else dict(results=[]);checks=[]
def ck(n,x):checks.append(dict(name=n,pass_=bool(x)))
for key in ['r12_files','ancestor_r11','ancestor_r10','ancestor_r09','ancestor_files']:
 for f in L[key]:
  p=B/f['path'];ck('source '+f['path'],p.stat().st_size==f['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256'])
old=json.load(open(B/'parallel-r12/representative/TRACK-SUMMARY.json'));ck('prior failed R12 retained',all(not x['completed'] for key in ['controller_runs','release_runs','simultaneous_runs','clearance_runs'] for x in old[key]) and old['prior_R11_physical_inspection_failures']==6 and old['prior_R08_failed']==1050);ck('scope retained',R['actual_body_actions']==0 and not R['actual_action_time_measured'] and not R['production_authorization'] and old['measured_LIVS_input_count']==0 and old['adult_pass_at_1mm_uncertainty']==0)
for x in R['diagnosis']:
 d=x['diagnosis'];f=x['first_fail'];pre='sole '+str(x['steps']);y=np.array(d['residual_vector_Nm']);P=np.array(f['corner_points'])-d['about_origin_xyz'];F=np.array(d['best_corner_forces_N']);ck(pre+' axes',d['axis_subset_feasible']['force_only'] and d['axis_subset_feasible']['roll_only'] and not d['axis_subset_feasible']['yaw_only'] and d['axis_subset_feasible']['pitch_only'] and not d['axis_subset_feasible']['all']);ck(pre+' independent force/moment',np.max(np.abs(F.sum(1)-f['forces_N']))<1e-7 and np.max(np.abs(np.cross(P,F).sum((0,1))+y-d['required_moment_Nm']))<1e-7 and abs(np.sum(np.abs(y))-d['min_L1_moment_residual_Nm'])<1e-7);ck(pre+' friction',np.min(F[:,:,1])>=-1e-8 and np.max(np.abs(F[:,:,0])+np.abs(F[:,:,2])-.4*F[:,:,1])<=1e-7)
for x in A['controls']:ck('independent '+x['name'],x['pass_'])
ck('original height center target unreachable',not json.load(open(D/'CENTER-TARGET.json'))['converged'])
for x in G['rows']:ck('center geometry '+str(x['drop_m']),x['pass_'] and x['reach_margin_m']>0 and np.linalg.norm(x['residual_m'])<1e-6 and all(g['clearance_lower_m']>=-.001 and not g['foot_collision'] for g in x['geometry']))
# Start state exactly from R10's baseline endpoint, with prior stance ankle (old) and zero velocity.
R10=json.load(open(B/'parallel-r10/representative/R10-COMPLIANT.json'))['baseline'];old_ankle=np.array([.49999999999999006,.07,.0725]);q0=np.r_[R10['endpoint'],old_ankle];v0=np.r_[R10['velocity'],np.zeros(3)]
for group,data in [('base',R),('center',C),('isolate',I),('fixture',T),('forward',W)]:
 for r in data['results']:
  pre=group+str((r['steps'],r['plan'],r['correction_limit_N']));q=np.array((T if group=='fixture' else W)['initial_q']) if group in ['fixture','forward'] else q0.copy();v=np.array((T if group=='fixture' else W)['initial_v']) if group in ['fixture','forward'] else v0.copy();n=r['steps'];required=3 if group in ['fixture','forward'] else 6 if group in ['center','isolate'] else 4 if r['plan']=='r12' else 5;ck(pre+' complete',r['completed']==(len(r['phases'])==required and all(p['completed'] for p in r['phases'])));release=[]
  for p in r['phases']:
   dt=p['duration_s']/n;hist=p['history'];ck(pre+p['name']+' count',len(hist)==p['accepted_steps'] and p['completed']==(len(hist)==n));errors=[];force=[];gaps=[];cor=[]
   for h in hist:
    qn=np.array(h['q']);vn=np.array(h['v']);errors.append(float(np.linalg.norm(qn-q-dt*vn)));q,v=qn,vn;force.append(h['normal_force_N']);gaps.append(h['gaps_m']);cor.append(h['correction_max_N'])
   ck(pre+p['name']+' actual integration/no coordinate clipping',max(errors,default=0)<1e-11 and np.max(np.abs(q-p['endpoint']))<1e-12 and np.max(np.abs(v-p['velocity']))<1e-12)
   if hist:
    F=np.array(force);g=np.array(gaps);ck(pre+p['name']+' normal separation all accepted',np.min(F)>=-1e-7 and np.min(g)>=-1e-6 and not np.any((g>1e-10)&(F*dt>1e-8)));ck(pre+p['name']+' correction finite all accepted',max(cor)<=r['correction_limit_N']+1e-9 and abs(max(cor)-p['max_correction_N'])<1e-9 and sum(c>0 for c in cor)<=p['correction_steps']);ck(pre+p['name']+' active count',np.array_equal(np.sum(F*dt>1e-8,axis=0),p['active_samples']))
   for s in p['samples']:
    X=np.array(s['corner_forces_N']);P=np.array(s['corner_points']);ck(pre+p['name']+' independent force moment',np.max(np.abs(X.sum((0,1))-s['force_N']))<1e-5 and np.max(np.abs(np.cross(P,X).sum((0,1))-s['moment_Nm']))<1e-5 and np.max(np.abs(X.sum(1)-s['foot_forces_N']))<1e-5);ck(pre+p['name']+' friction and same geometry',np.min(X[:,:,1])>=-1e-8 and np.max(np.abs(X[:,:,0])+np.abs(X[:,:,2])-.4*X[:,:,1])<=1e-6 and all(g['ok'] and g['clearance_m']>=-.001 and g['floor_min_m']>=-1e-6 and not g['foot_collision'] for g in s['geometry']));ck(pre+p['name']+' no positive contact work/net actuator force',not s['diagnostics']['positive_gap_force'] and s['diagnostics']['max_tangent_work_J']<=1e-8 and np.linalg.norm(s['relative_actuator_net_force_N'])<1e-10)
  for e in r['events']:
   p=next(p for p in r['phases'] if p['name']==e['phase']);k=e['k'];h=p['history'][k];f=['new','old'].index(e['foot']);ck(pre+' accepted event',k<p['accepted_steps'] and e['position_reset_m']==0 and (e['type']!='release' or (h['normal_force_N'][f]*p['duration_s']/n<=1e-8 and h['gaps_m'][f]>=-1e-6)))
# R12 baseline exact 120/240 counts and held geometry retained; 480 is new comparable actual run.
for s in ([120,240] if R['results'] else []):
 r=next(r for r in R['results'] if r['steps']==s and r['plan']=='r12' and r['correction_limit_N']==0);oldrun=next(r for r in old['clearance_runs'] if r['steps']==s);ck('matched R12 prior '+str(s),sum(p['accepted_steps'] for p in r['phases'])==oldrun['accepted_steps'] and not r['completed'])
if (D/'R13-CENTERED-FIXTURE.json').exists() and (D/'R13-FIXTURE-CHECKPOINT.json').exists():
 checkpoint=json.load(open(D/'R13-FIXTURE-CHECKPOINT.json'))['result'];match=next(r for r in T['results'] if r['steps']==120 and r['correction_limit_N']==0);ck('independent 120 fixture replay exact',checkpoint==match)
# Selected independent replays can be partial coverage; recorded results must match exactly.
for family in ['base','center','isolate','fixture']:
 f=D/f'REPLAY-{family}.json'
 if f.exists():
  e=json.load(open(f));ck('selected replay '+family,e['pass_'] and e['expected_sha256']==e['actual_sha256'])
for f in D.glob('REPLAY-POSITIVE-*.json'):
 e=json.load(open(f));ck('positive replay '+f.name,e['pass_'] and e['completed'] and e['expected_sha256']==e['actual_sha256'])
for f in ['replay-before.sha256','center-before.sha256','controls-before.sha256']:
 if (D/f).exists():
  for l in (D/f).read_text().splitlines():h,n=l.split();ck('replay '+n,hashlib.sha256((D/n).read_bytes()).hexdigest()==h)
summary=dict(scope=R['scope'],complete_candidate_files={n:(D/n).exists() for n in ['R13-CANDIDATES.json','R13-CENTER-CONTROL.json','R13-ISOLATED-RELEASE.json','R13-CENTERED-FIXTURE.json','R13-FORWARD-FIXTURE.json']},actual_body_actions=0,body_qualified=False,production_authorization=False,actual_action_time_measured=False,measured_LIVS_input_count=0,input_measurements_required=18,articulated_rigid_body_segments=7,prior_R12_no_full_completion=True,adult_pass_at_1mm_uncertainty=0,utensil_grip_verified=False,checks_pass=sum(x['pass_'] for x in checks),checks_total=len(checks))
for group,data in [('base',R),('center',C),('isolate',I),('fixture',T),('forward',W)]:
 summary[group+'_runs']=[]
 for r in data['results']:
  summary[group+'_runs'].append(dict(steps=r['steps'],plan=r['plan'],correction_limit_N=r['correction_limit_N'],completed=r['completed'],phases={p['name']:dict(completed=p['completed'],accepted_steps=p['accepted_steps'],active_samples=p['active_samples'],correction_steps=p['correction_steps'],max_correction_N=p['max_correction_N'],max_penetration_m=p['max_penetration_m']) for p in r['phases']},events=r['events'],endpoint=r['endpoint'],velocity=r['velocity']))
(D/'TRACK-SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n');(D/'verification.json').write_text(json.dumps(checks,indent=2)+'\n');print(summary['checks_pass'],summary['checks_total']);assert all(x['pass_'] for x in checks)
