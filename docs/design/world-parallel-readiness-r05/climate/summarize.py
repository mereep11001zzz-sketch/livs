from pathlib import Path
import json
P=Path(__file__).resolve().parent
J=lambda p:json.loads(p.read_text())
R=P.parents[1]/'parallel-r04'
base=J(R/'climate/DYNAMIC-RESULTS.json');energy=J(P/'ENERGY-ADJOINT-RESULTS.json');pv=J(P/'PV-CONSTRAINED-RESULTS.json');t=J(P/'TENDENCY-RESULTS.json');long=J(P/'LONG-TIME-RESULTS.json');g=J(P/'DYNAMIC-GATES.json');inp=J(P/'IMPLEMENTATION-INPUT.json')
checks=[]
def ck(n,v):checks.append(dict(name=n,passed=bool(v)));assert v,n
for x in (base,energy,pv):
 ck('same trial grid '+str(x['passed']),[(r['radius_m'],r['level']) for r in x['runs']]==[(r,l) for r in g['radius_m'] for l in g['levels']])
 ck('not qualified',x['global_qualified'] is False and x['f06_qualified_rows_produced']==0)
ck('prior original failure retained',base['passed']==112 and base['failed']==2)
ck('energy comparison failure retained',energy['passed']==110 and energy['failed']==4)
ck('structural derivative controls',t['passed']==36 and t['failed']==0)
ck('all long runs present',len(long['runs'])==12 and all(r['completed'] for r in long['runs']))
ck('candidate admission blocked',not inp['allow_as_F06'] and not inp['actual_weather'] and not inp['actual_supply'])
long_checks=[]
for r in long['runs']:
 if r['level']==4:
  for k in ('height','velocity','pv'):
   # R04 short-time threshold applied as a diagnostic only, not newly frozen long-time gate.
   th=g['thresholds']['finest_'+k+'_relative'];val=r[k+'_relative']
   long_checks.append(dict(method=r['method'],case=r['case'],metric=k,threshold=th,observed=val,passed=val<th))
rows={r['method']+'/'+r['case']:r for r in long['runs'] if r['level']==4}
a,b,c=base['runs'][2],energy['runs'][2],pv['runs'][2]
s={'scope':'energy adjoint and global curl-constrained diagnostic; no adopted local production scheme','global_qualified':False,'f06_qualified_rows_produced':0,'actual_supply_rows':0,'production_authorization':False,'short_baseline_pass':base['passed'],'short_baseline_fail':base['failed'],'short_energy_pass':energy['passed'],'short_energy_fail':energy['failed'],'short_pv_legacy_pass':pv['passed'],'short_pv_legacy_fail':pv['failed'],'short_pv_legacy_control_limitation':'no_coriolis and no_relative_vorticity disable global repair; not matched attribution; independent tendency controls separate','tendency_checks_pass':t['passed'],'tendency_checks_fail':t['failed'],'long_completed':len(long['runs']),'long_finest_diagnostic_pass':sum(x['passed'] for x in long_checks),'long_finest_diagnostic_fail':sum(not x['passed'] for x in long_checks),'finest_short_moving':{k:{'pv_relative':v['moving']['pv_relative'],'energy_relative':v['moving']['energy_relative'],'potential_enstrophy_relative':v['moving']['potential_enstrophy_relative']} for k,v in [('base',a),('energy',b),('pv',c)]},'finest_short_steady_pv_relative':c['steady']['pv_relative'],'finest_long_moving_pv_relative':rows['dynamics_pv/moving']['pv_relative'],'finest_long_steady_pv_relative':rows['dynamics_pv/steady']['pv_relative'],'finest_long_moving_height_relative':rows['dynamics_pv/moving']['height_relative'],'finest_long_steady_height_relative':rows['dynamics_pv/steady']['height_relative'],'long_steady_energy_relative':rows['dynamics_pv/steady']['energy_relative'],'candidate_state':'candidate-state.npz','state_interface':'IMPLEMENTATION-INPUT.json','replay':'OPENBLAS_NUM_THREADS=1 bash reproduce.sh; sha256sum -c replay-before.sha256','new_skill_recognized':0}
(P/'LONG-TIME-DIAGNOSTIC-GATES.json').write_text(json.dumps({'scope':'R04 thresholds applied to 10x time as diagnostic; long-time acceptance not adopted', 'checks':long_checks},indent=2)+'\n')
(P/'SUMMARY-CHECKS.json').write_text(json.dumps({'checks':checks,'passed':len(checks),'failed':0},indent=2)+'\n')
(P/'TRACK-SUMMARY.json').write_text(json.dumps(s,indent=2)+'\n')
