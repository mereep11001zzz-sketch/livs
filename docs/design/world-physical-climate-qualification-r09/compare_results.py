import json,numpy as np
from pathlib import Path
def j(f):return json.load(open(f))
r=j('rain-results.json');w=j('wrf-results.json')['rows'];t=j('tvd-rain-results.json');s=j('sedimentation-results.json');p=j('parcel-results.json');i=j('ice-results.json');pr=j('profile-results.json');c=j('cloud-optics-results.json')
matches=[]
for a in r['rows']:
 if 'case' not in a or a['disable_evap'] or a['disable_sed']:continue
 b=next(x for x in w if x['case']==a['case'] and x['n']==a['n'] and x['dt']==a['dtcap'] and x['precision']=='double')
 matches.append({'case':a['case'],'n':a['n'],'dt':a['dtcap'],'candidate_rain':a['ground_rain_kgm2'],'WRF_rain':b['ground_rain_kgm2'],'difference':a['ground_rain_kgm2']-b['ground_rain_kgm2']})
grid=[]
for case in ['cloud_dry','cloud_humid','rain_dry','rain_humid']:
 v={m:[x['ground_rain_kgm2'] for x in t['rows'] if x['case']==case and x['sed_scheme']==m] for m in ['donor','TVD']}
 grid.append({'case':case,'grids':[40,80,160],'donor':v['donor'],'TVD':v['TVD'],'donor_40_160_difference':abs(v['donor'][0]-v['donor'][-1]),'TVD_40_160_difference':abs(v['TVD'][0]-v['TVD'][-1])})
wrf_double=max(x['max_water_error_rel'] for x in w if x['precision']=='double');wrf_single=max(x['max_water_error_rel'] for x in w if x['precision']=='single')
out={'parcel_count':len(p['rows']),'planet_matched_R08_inlet':p['loaded_control'],'rain_candidates':len(r['rows']),'rain_checks':r['passed'],'wrf_count':len(w),'wrf_max_water_error_double':wrf_double,'wrf_max_water_error_single':wrf_single,'matches54':matches,'max_ground_abs_difference_kgm2':max(abs(x['difference']) for x in matches),'TVD_24_conservation':t['all_conservation'],'TVD_grid':grid,'linear_transport_cases':len(s['rows']),'profile_cases':len(pr['rows']),'ice_cases':len(i['phase_cases']),'ldl_cases':len(i['LDL_cases']),'cloud_optics_cases':len(c['rows']),'cloud_geometric_max_rel':max(abs(z['geometric_relative_error']) for z in c['rows'] if z['in_table']),'scope':'Limited physical tests; no global or product acceptance.'}
json.dump(out,open('SUMMARY.json','w'),indent=2)
print('max WRF rain absolute diff',out['max_ground_abs_difference_kgm2'],'WRF closure',wrf_double,wrf_single)
for x in matches:
 if x['n']==80 and x['dt']==2.5:print(x)
