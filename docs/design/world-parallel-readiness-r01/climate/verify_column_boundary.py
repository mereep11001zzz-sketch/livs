"""Independent readback of frozen R21 histories, before any global coupling.
Bottom water-phase increments telescope; fixed pillar cannot force a globe.
No new microphysical integration here; no global or supply acceptance."""
import json,pathlib,hashlib,csv,argparse,math
import numpy as np
P=pathlib.Path(__file__).resolve().parent; O=P/'results'
base=argparse.ArgumentParser();base.add_argument('--restored',type=pathlib.Path,default=P.parent.parent/'r21/work/readback-final/restored');q=base.parse_args()
manifest=json.loads((P/'source'/'r21-PUBLICATION-MANIFEST.json').read_text());files={r['path']:r for r in manifest['files']}
provenance=[]
def verified(path):
 p=q.restored/path;r=files[path];b=p.read_bytes();h=hashlib.sha256(b).hexdigest();assert h==r['sha256'] and len(b)==r['bytes'],path
 provenance.append(dict(path=path,source_commit='7c2d902be565b7992a6c62fa9ff64110903787d0',sha256=h,bytes=len(b),archived_source='world-physical-climate-qualification-r21/PUBLICATION-MANIFEST.json'));return p
code=verified('moving_column.py');drivers=[verified(k) for k in ('moving_column-pre-sweep.py','moving_column-short.py','moving_column-sweep1.py','MIXED-INPUTS.json','GATES-FROZEN.json','matrix.json')]
gate=json.loads(drivers[-2].read_text());matrix=json.loads(drivers[-1].read_text())
# hist source moving_column record(): t, group water[5], ground water phase[2],
# ground particle count, rime mass & vol still aloft, overflow, low etc, ledger.
# group water already includes overflow + trace; DO NOT add overflow twice.
assert 'hist.append([t,*w.sum(1),*ground[:,1]' in code.read_text()
assert 'eg+=fallout' in code.read_text() and 'return row,np.array(hist)' in code.read_text() and 'E=(H+G*z*w.sum(0)).sum()+eg' in code.read_text()
results=[];intervals=[];stopped=[]
for case in matrix:
 key=case['key'];j=verified('parts/'+key+'.json');n=verified('parts/'+key+'.npz')
 row=json.loads(j.read_text());z=np.load(n);hist=z['hist']
 assert hist.shape[1]==32 and len(hist)>=1 and np.all(np.isfinite(hist))
 t=hist[:,0];water=hist[:,1:6].sum(axis=1);ground=hist[:,6:8];ini=row['initial_water']
 closure=(water+ground.sum(axis=1)-ini)/ini;worst=float(np.max(np.abs(closure)))
 assert worst<=gate['water_relative_max']
 assert abs(ground[-1,0]-row['ground_liquid'])<=1e-12 and abs(ground[-1,1]-row['ground_ice'])<=1e-12
 if not row['completed']:
  assert t[-1]==0. and not np.any(ground) and row['reason']=='initial unresolved mass',key
  stopped.append(dict(key=key,reason=row['reason'],status='REJECT_NO_INTERVAL',input_hash=files['parts/'+key+'.json']['sha256']));continue
 # complete fixed pillar: must have monotonic time and cumulative ground phase;
 # segment amounts and rates derived, NOT instantaneous global rates.
 dt=np.diff(t);d=np.diff(ground,axis=0)
 assert np.all(dt>0) and t[0]==0. and t[-1]==row['time_s'] and row['time_s']==case['duration']
 assert np.min(d)>=-1e-16
 assert np.max(np.abs(d.sum(axis=0)-(ground[-1]-ground[0])))<1e-12
 assert float(np.max(np.abs(ground[0])))<=1e-15
 for k,(dl,di) in enumerate(d):
  assert dl>=0. and di>=0.,(key,k,dl,di)
  intervals.append(dict(column_case=key,interval_start_world_s=int(t[k]),interval_end_world_s=int(t[k+1]),
    bottom_liquid_kg_m2=float(dl),bottom_ice_kg_m2=float(di),mean_bottom_liquid_kg_m2_world_s=float(dl/dt[k]),mean_bottom_ice_kg_m2_world_s=float(di/dt[k]),qualification='FIXED_COLUMN_DIAGNOSTIC_ONLY',climate_grid_id='',ground_energy_export_J_m2='',allow_as_supply=False))
 results.append(dict(case=key,interval_count=len(dt),duration_world_s=t[-1],bottom_liquid_kg_m2=ground[-1,0],bottom_ice_kg_m2=ground[-1,1],bottom_total_kg_m2=ground[-1].sum(),
    history_water_relative_max=worst,reported_water_relative=row['water_relative'],reported_energy_relative=row['energy_relative'],status='FIXED_COLUMN_DIAGNOSTIC_ONLY'))
assert len(results)==37 and len(stopped)==2
# Transfer admission deliberately rejects double-counted overflow, absent geography,
# missing bottom energy, and any attempt to classify fixed columns as regional climate.
def admit_global(record):
 return (record['qualification']=='INDEPENDENT_COUPLED_QUALIFIED' and bool(record['climate_grid_id']) and record['ground_energy_export_J_m2'] is not None and bool(record['source_manifest_sha256']) and record['carrier_mass_conservative'] is True)
sample={'qualification':'FIXED_COLUMN_DIAGNOSTIC_ONLY','climate_grid_id':None,'ground_energy_export_J_m2':None,'source_manifest_sha256':hashlib.sha256((P/'source'/'r21-PUBLICATION-MANIFEST.json').read_bytes()).hexdigest(),'carrier_mass_conservative':True}
control=sample|{'qualification':'INDEPENDENT_COUPLED_QUALIFIED','climate_grid_id':'synthetic-test-id','ground_energy_export_J_m2':1.}
checks={'all_r21_cases_restored':True,'completed_37_stopped_2':True,'fixed_column_cumulative_water_balance':True,'all_completed_ground_phase_matches_source_json':True,'phase_increments_nonnegative_and_telescope':True,
        'fixed_column_global_admission_reject':not admit_global(sample),
        'synthetic_schema_positive':admit_global(control),
        'synthetic_no_region_reject':not admit_global(control|{'climate_grid_id':None}),
        'synthetic_no_energy_reject':not admit_global(control|{'ground_energy_export_J_m2':None}),
        'synthetic_nonconservative_reject':not admit_global(control|{'carrier_mass_conservative':False})}
assert all(checks.values())
with (O/'r21-bottom-phase-intervals.tsv').open('w',newline='') as f:
 w=csv.DictWriter(f,list(intervals[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(intervals)
out=dict(scope='fixed-column boundary history diagnostic only',production_authorization=False,global_climate_qualified=False,allow_as_supply=False,completed_cases=len(results),rejected_initial_unresolved_cases=len(stopped),rows=len(intervals),max_history_water_error=max(r['history_water_relative_max'] for r in results),source_verified_files=len(provenance),checks=checks,results=results,stopped=stopped,
limitations=['No actual global climate-grid region or absolute date.','Bottom enthalpy export used internally but not exported as an interval series; no synthetic energy value.','No horizontal/vertical air motion or cloud coverage in driver; diagnostic cannot drive climate or supply.'])
(O/'r21-bottom-boundary-audit.json').write_text(json.dumps(out,indent=2)+'\n')
(P/'r21-input-hashes.json').write_text(json.dumps(provenance,indent=2)+'\n')
print('39 cases / complete',len(results),'stop',len(stopped),'intervals',len(intervals),'water max',out['max_history_water_error'],'source files',len(provenance),'tests',sum(checks.values()),len(checks))
