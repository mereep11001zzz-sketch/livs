import json,numpy as np
from pathlib import Path
p=Path(__file__).parent
def j(f):return json.load(open(p/f))
P=j('parcel-results.json');R=j('rain-results.json');W=j('wrf-results.json');T=j('tvd-rain-results.json');I=j('ice-results.json');S=j('sedimentation-results.json');C=j('cloud-optics-results.json');pr=j('profile-results.json');su=j('SUMMARY.json')
tests={'parcel_118':P['passed']==118 and not P['failed'],'parcel_117':len(P['rows'])==117,'rain_checks90':R['passed']==90 and not R['failed'],'rain_rows61':len(R['rows'])==61,'WRF60':len(W['rows'])==60 and all(x['finite'] for x in W['rows']),'WRF_double_conservation':su['wrf_max_water_error_double']<1e-10,'WRF_matching54':len(su['matches54'])==54,'TVD24_conservation':len(T['rows'])==24 and T['all_conservation'],'TVD_grid_reduced':all(z['TVD_40_160_difference']<z['donor_40_160_difference'] for z in su['TVD_grid']),'sediment32':len(S['rows'])==32 and S['conservation_all'],'ice45':len(I['phase_cases'])==45 and I['phase_checks'],'ice_LDL18':len(I['LDL_cases'])==18 and I['ldl_checks'],'profile18':len(pr['rows'])==18 and all(z['pass_local_ledgers'] for z in pr['rows']),'cloud_optics48':len(C['rows'])==48 and all(z['in_table'] for z in C['rows']),'explicit_cloud_table_invalid_preserved':any(not z['complete'] for z in j('cloud-column-optics.json')),'raw_rain_history57':len(np.load(p/'rain-history.npz').files)==57,'raw_TVD24':len(np.load(p/'tvd-rain-profiles.npz').files)==24,'raw_WRF60':len(np.load(p/'wrf-history.npz').files)==60}
out={'checks':tests,'passed':sum(tests.values()),'failed':[k for k,v in tests.items() if not v],'scope':'Readback and diagnostic checks, not product acceptance.'}
json.dump(out,open(p/'audit-results.json','w'),indent=2);print(out)
if out['failed']:raise SystemExit(1)
