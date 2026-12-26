#!/usr/bin/env python3
"""Read frozen QA JSON (no model run), expose every pass change and distance-to-control metrics without posthoc acceptance."""
import argparse,json,pathlib
p=argparse.ArgumentParser();p.add_argument('--dir',type=pathlib.Path,required=True);a=p.parse_args()
r=json.loads((a.dir/'regional-verification.json').read_text())['comparison'];s=json.loads((a.dir/'secondary-diagnostic.json').read_text())['cases'];rows={v['case']:v for v in r}
def broad(k):return {v['id']:v for v in rows[k]['broad_17_plus_5']['sites']}|{v['name']:v for v in rows[k]['broad_17_plus_5']['contrasts']}
def local(k):return {v['id']:v for v in rows[k]['frozen_local_30']['split_results']['all']['checks']}
report={}
for k in ['D','G','U','X','C']:
 if k not in rows:continue
 b=broad(k);l=local(k);g=s[k]['group_metrics'];c=g['OMN_south_coast'];i=g['OMN_south_interior'];co=g['OMN_south_coast_unchanged_below100m'];io=g['OMN_south_interior_unchanged_below100m']
 h=g['OMN_hajar'];hi=g['OMN_hajar_interior'];ar=g['ARE_NE'];ai=g['ARE_SW']
 m={v:{'actual':l[v]['values'],'passed':l[v]['pass']} for v in l if v.startswith(('KWT-','QAT-','PSX-'))}
 report[k]={'broad_pass':sum(v['passed'] for v in b.values()),'local_pass':sum(v['pass'] for v in l.values()),'broad_failed':[v for v,q in b.items() if not q['passed']],'local_failed':[v for v,q in l.items() if not q['pass']],'local_changed_pass_vs_G':{v:[local('G')[v]['pass'],q['pass']] for v,q in l.items() if q['pass']!=local('G')[v]['pass']},'broad_changed_pass_vs_G':{v:[broad('G')[v]['passed'],q['passed']] for v,q in b.items() if q['passed']!=broad('G')[v]['passed']},'Dhofar_summer_P_coast_vs_interior':[c['P_model_seasons_mm'][1],i['P_model_seasons_mm'][1],c['P_model_seasons_mm'][1]/max(i['P_model_seasons_mm'][1],.1)],'Dhofar_fixed_lowland_summer_P':[co['P_model_seasons_mm'][1],io['P_model_seasons_mm'][1],co['P_model_seasons_mm'][1]/max(io['P_model_seasons_mm'][1],.1)],'Dhofar_fixed_lowland_summer_T':[co['native_lapse_T_C'][1],io['native_lapse_T_C'][1]],'Dhofar_inner_P_dry_proxy':i['P_over_bare_thermal_proxy'],'Hajar_upland_vs_inner_P':[h['coarse_annual_P_mm'],hi['coarse_annual_P_mm'],h['coarse_annual_P_mm']/max(hi['coarse_annual_P_mm'],.1)],'ARE_upland_vs_inner_P':[ar['coarse_annual_P_mm'],ai['coarse_annual_P_mm'],ar['coarse_annual_P_mm']/max(ai['coarse_annual_P_mm'],.1)],'dry_country_season_test':m,'original_transect':{q['id']:q['metrics']['P_model_seasons_mm'][1] for q in s[k]['original_transect_samples']['Dhofar'] if q['id'] in (1642848,1627848,1540847)}}
(a.dir/'cause-comparison.json').write_text(json.dumps(report,indent=2)+'\n')
for k,v in report.items():
 print(k, v['broad_pass'],v['local_pass'],'vsG broad',v['broad_changed_pass_vs_G'],'vsG local',v['local_changed_pass_vs_G'],'summer lowland P',v['Dhofar_fixed_lowland_summer_P'],'upland ratios',v['Hajar_upland_vs_inner_P'][-1],v['ARE_upland_vs_inner_P'][-1])
