import pathlib,json,hashlib,numpy as np
D=pathlib.Path(__file__).resolve().parent;B=D.parents[1];LOCK=json.load(open(D/'SOURCE-LOCK.json'));R13C=json.load(open(B/'parallel-r13/body/R13-CENTER-CONTROL.json'));R13F=json.load(open(B/'parallel-r13/body/R13-FORWARD-FIXTURE.json'));R13S=json.load(open(B/'parallel-r13/body/TRACK-SUMMARY.json'));FIX=json.load(open(B/'parallel-r13/body/R13-CENTERED-FIXTURE.json'));checks=[]
def ck(n,x):checks.append(dict(name=n,pass_=bool(x)))
for key in ['r13_files','ancestor_r12','ancestor_r11','ancestor_r10','ancestor_r09','ancestor_files']:
 for f in LOCK[key]:
  p=B/f['path'];ck('source '+f['path'],p.stat().st_size==f['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256'])
ck('R13 independent fixture and continuation separate',sum(r['completed'] for k in ['base_runs','center_runs','isolate_runs'] for r in R13S[k])==0 and sum(r['completed'] for k in ['fixture_runs','forward_runs'] for r in R13S[k])==3 and R13S['actual_body_actions']==0 and R13S['measured_LIVS_input_count']==0 and R13S['adult_pass_at_1mm_uncertainty']==0 and not R13S['production_authorization'])
C=json.load(open(D/'R14-CONTROLS.json'));[ck('independent '+x['name'],x['pass_']) for x in C['controls']];
if (D/'R14-SWEEP-CONTROLS.json').exists():
 [ck('sweep '+x['name'],x['pass_']) for x in json.load(open(D/'R14-SWEEP-CONTROLS.json'))['controls']]
R=json.load(open(D/'R14-CANDIDATES.json')) if (D/'R14-CANDIDATES.json').exists() else dict(results=[json.load(open(f)) for f in sorted(D.glob('R14-RUN-*.json'))]);T=json.load(open(D/'R14-TRACKED.json')) if (D/'R14-TRACKED.json').exists() else dict(results=[json.load(open(f)) for f in sorted(D.glob('R14-TRACKED-RUN-*.json'))]);
Z=json.load(open(D/'R14-SCALED.json')) if (D/'R14-SCALED.json').exists() else dict(results=[json.load(open(f)) for f in sorted(D.glob('R14-SCALED-[0-9]*.json'))]);
Y=json.load(open(D/'R14-NORMALIZED.json')) if (D/'R14-NORMALIZED.json').exists() else dict(results=[json.load(open(f)) for f in sorted(D.glob('R14-NORMALIZED-[0-9]*.json'))]);
for label,data in [('base',R),('tracked',T),('scaled',Z),('normalized',Y)]:
 for r in data['results']:
  if r.get('skipped'):continue
  pre=label+str((r['steps'],r['case'],r['limit_N']));n=r['steps'];q=np.array(r['initial_q']);v=np.array(r['initial_v']);
  if r['start_kind']=='center':
   old=next(x for x in R13C['results'] if x['steps']==n and x['plan']=='com-3' and x['correction_limit_N']==20);p=next(p for p in old['phases'] if p['name']=='center');ck(pre+' continuous prior start',p['completed'] and np.array_equal(q,p['endpoint']) and np.array_equal(v,p['velocity']));required=6 if r['case']=='stick-first' else 5
  else:
   old=next(x for x in R13F['results'] if x['steps']==n);ck(pre+' independent fixture exact continuation',old['completed'] and np.array_equal(q,old['endpoint']) and np.array_equal(v,old['velocity']));required=1
  if r['start_kind']=='center':
   st=[p for p in r['phases'] if p['name']=='stabilize' and p['completed']];
   if st:ck(pre+' target bridge measured finite',np.isfinite(np.max(np.abs(np.array(st[0]['endpoint'])-FIX['initial_q']))) and np.isfinite(np.max(np.abs(st[0]['velocity']))))
  ck(pre+' completed',r['completed']==(len(r['phases'])==required and all(p['completed'] for p in r['phases'])));ck(pre+' no geometric reset',all(e['position_reset_m']==0 for e in r['events']))
  for p in r['phases']:
   dt=p['duration_s']/n;hist=p['history'];ck(pre+p['name']+' sample count',len(hist)==p['accepted_steps'] and p['completed']==(len(hist)==n));err=[];forces=[];gaps=[];corr=[];nets=[];slide=[]
   for h in hist:
    qn=np.array(h['q']);vn=np.array(h['v']);err.append(np.linalg.norm(qn-q-dt*vn));q,v=qn,vn;forces.append(h['normal_force_N']);gaps.append(h['gaps_m']);corr.append(h['correction_max_N']);nets.append(h['relative_force_net_N']);slide.append(abs(h['actual_slide_m_s']-h['slide_target_m_s']))
   ck(pre+p['name']+' actual time integration',max(err,default=0)<1e-11 and np.max(np.abs(q-p['endpoint']))<1e-12 and np.max(np.abs(v-p['velocity']))<1e-12)
   if hist:
    F=np.array(forces);g=np.array(gaps);ck(pre+p['name']+' unilateral gap all samples',np.min(F)>=-1e-7 and np.min(g)>=-1e-6 and not np.any((g>1e-10)&(F*dt>1e-8)));ck(pre+p['name']+' no external net actuator force',np.max(np.abs(nets))<1e-8);ck(pre+p['name']+' bound',max(corr)<=r['limit_N']+1e-9 and abs(max(corr)-p['max_correction_N'])<1e-8);ck(pre+p['name']+' contact count',np.array_equal(np.sum(F*dt>1e-8,axis=0),p['active_samples']));
    if p['name']=='slide':ck(pre+' actual exact slide velocity and both contacts',max(slide)<1e-8 and p['active_samples']==[len(hist),len(hist)])
   for s in p['samples']:
    X=np.array(s['corner_forces_N']);P=np.array(s['corner_points']);F=np.array(s['foot_forces_N']);ck(pre+p['name']+' independent force and moment',np.max(np.abs(X.sum((0,1))-s['force_N']))<1e-5 and np.max(np.abs(np.cross(P,X).sum((0,1))-s['moment_Nm']))<1e-5 and np.max(np.abs(X.sum(1)-F))<1e-5);ck(pre+p['name']+' friction/geometry',np.min(X[:,:,1])>=-1e-8 and np.max(np.abs(X[:,:,0])+np.abs(X[:,:,2])-.4*X[:,:,1])<=1e-6 and all(g['ok'] and g['clearance_m']>=-.001 and g['floor_min_m']>=-1e-6 and not g['foot_collision'] for g in s['geometry']));ck(pre+p['name']+' no adhesive force or positive tangent work',not s['diagnostics']['positive_gap_force'] and s['diagnostics']['max_tangent_work_J']<=1e-8)
    if p['name']=='slide' and s['diagnostics']['slide_target_m_s']>1e-12:ck(pre+' slide friction saturation',abs(F[0,0]+.4*F[0,1])<1e-5 and abs(F[0,2])<1e-5)
  terminal=bool(r['completed'] and r['phases'][-1]['name']=='terminal' and r['phases'][-1]['active_samples']==[0,n] and np.max(np.abs(r['velocity']))<=.001 and r['endpoint'][4]-.04>=.008);ck(pre+' terminal stop separate',r['terminal_hold_pass']==terminal)
  if terminal:
   pterm=r['phases'][-1];dt=pterm['duration_s']/n;tail=pterm['history'][-int(round(.5/dt)):];ck(pre+' independent stable 0.5s dwell',len(tail)*dt>=.49 and max(np.max(np.abs(x['v'])) for x in tail)<=.001 and min(x['gaps_m'][0] for x in tail)>=.008 and all(x['normal_force_N'][0]*dt<=1e-8 and x['normal_force_N'][1]>0 for x in tail))

  for e in r['events']:
   p=next(x for x in r['phases'] if x['name']==e['phase']);h=p['history'][e['k']];i=['new','old'].index(e['foot']);ck(pre+' accepted contact event',e['k']<p['accepted_steps'] and e['position_reset_m']==0 and (e['type']!='release' or (h['normal_force_N'][i]*p['duration_s']/n<=1e-8 and h['gaps_m'][i]>=-1e-6)))
if (D/'R14-SCALE-DIAGNOSIS.json').exists():
 d=json.load(open(D/'R14-SCALE-DIAGNOSIS.json'));a,b=d['results'];ck('480 original numerical positive-gap force retained',not a['solution'] and a['candidate_diagnostics'][0]['positive_gap_force']);ck('480 same sample scaled physical solution',b['solution'] and not b['accepted_diagnostics']['positive_gap_force'] and b['accepted_diagnostics']['normal_residual_Ns']<1e-7)
if (D/'R14-NORMALIZED-120.json').exists() and (D/'R14-SCALED-120.json').exists():
 ck('120 reference weight unchanged',json.load(open(D/'R14-NORMALIZED-120.json'))==json.load(open(D/'R14-SCALED-120.json')))
for f in ['controls-before.sha256','diagnosis-before.sha256']:
 if (D/f).exists():
  for l in (D/f).read_text().splitlines():h,n=l.split();ck('replay '+n,hashlib.sha256((D/n).read_bytes()).hexdigest()==h)
for f in D.glob('REPLAY-*.json'):
 x=json.load(open(f));ck('route replay '+f.name,x['pass_'] and x['expected_sha256']==x['actual_sha256'])
G=json.load(open(D/'R14-CONTINUOUS-GEOMETRY.json')) if (D/'R14-CONTINUOUS-GEOMETRY.json').exists() else dict(results=[])
if G.get('source_r07_sha256'):
 f=B/'parallel-r07/representative/run.py';ck('geometry R07 fixed source',hashlib.sha256(f.read_bytes()).hexdigest()==G['source_r07_sha256'])
# Geometry certificates retain unverified segments separately (not reclassify as accepted continuous).
for g in G['results']:ck('geometry certificate accounting '+g['family']+str(g['steps']),g['pass_']==all(p['pass_'] and not p['unverified_or_failed'] for p in g['phases']))
summary=dict(scope='R13 exact center-state continuation; projected physical slide and end-velocity optimization',actual_body_actions=0,body_qualified=False,production_authorization=False,actual_action_time_measured=False,measured_LIVS_input_count=0,input_measurements_required=18,prior_R13_independent_positive=3,prior_R13_continuation_full=0,adult_pass_at_1mm_uncertainty=0,utensil_grip_verified=False,complete_files={'base':(D/'R14-CANDIDATES.json').exists(),'tracked':(D/'R14-TRACKED.json').exists(),'continuous':(D/'R14-CONTINUOUS-GEOMETRY.json').exists(),'scaled':(D/'R14-SCALED.json').exists(),'normalized':(D/'R14-NORMALIZED.json').exists()},checks_pass=sum(x['pass_'] for x in checks),checks_total=len(checks),continuous_geometry=[dict(family=x['family'],steps=x['steps'],pass_=x['pass_'],certified_subintervals=sum(p['certified_subintervals'] for p in x['phases']),failed_steps=sum(len(p['unverified_or_failed']) for p in x['phases'])) for x in G['results']])
for label,data in [('base',R),('tracked',T),('scaled',Z),('normalized',Y)]:
 summary[label+'_runs']=[]
 for r in data['results']:
  if r.get('skipped'):continue
  st=[p for p in r['phases'] if p['name']=='stabilize' and p['completed']];bridge_err=float(np.max(np.abs(np.array(st[0]['endpoint'])-FIX['initial_q']))) if st else None;bridge_vel=float(np.max(np.abs(st[0]['velocity']))) if st else None
  summary[label+'_runs'].append(dict(bridge_stabilize_position_inf_m=bridge_err,bridge_stabilize_velocity_inf_m_s=bridge_vel,bridge_match_pass=bool(st and bridge_err<=1e-4 and bridge_vel<=1e-4),steps=r['steps'],case=r['case'],limit_N=r['limit_N'],start_kind=r['start_kind'],completed=r['completed'],terminal_hold_pass=r['terminal_hold_pass'],terminal_last_half_s=(lambda p,dt:dict(duration_s=len(p['history'][-int(round(.5/dt)):])*dt,max_speed_m_s=max(np.max(np.abs(h['v'])) for h in p['history'][-int(round(.5/dt)):]),min_new_gap_m=min(h['gaps_m'][0] for h in p['history'][-int(round(.5/dt)):]),max_new_gap_m=max(h['gaps_m'][0] for h in p['history'][-int(round(.5/dt)):])) if p['history'] else None)(r['phases'][-1],r['phases'][-1]['duration_s']/r['steps']) if r['phases'][-1]['name']=='terminal' else None,endpoint=r['endpoint'],velocity=r['velocity'],events=r['events'],phases={p['name']:dict(completed=p['completed'],accepted_steps=p['accepted_steps'],active_samples=p['active_samples'],max_correction_N=p['max_correction_N'],max_penetration_m=p['max_penetration_m'],max_forward_residual=p['max_forward_residual']) for p in r['phases']}))
(D/'TRACK-SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n');(D/'verification.json').write_text(json.dumps(checks,indent=2)+'\n');print(summary['checks_pass'],summary['checks_total']);assert all(x['pass_'] for x in checks)
