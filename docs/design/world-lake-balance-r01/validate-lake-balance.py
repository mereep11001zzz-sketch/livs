"""Independent arithmetic and routing checks of saved comparison year ledgers."""
import json,math
from pathlib import Path
P=Path(__file__).resolve().parent;maxerr=0.;count=0
sets=[json.load(open(P/f)) for f in ['lake-balance-review.json','shallow-balance-review.json']]
for r in sets:
    cap={x['id']:x['capacity_km3'] for x in r['comparison']};routes=r['upstream_connections']
    assert len(r['runs'])==6
    for run in r['runs']:
        rows=run['results']
        for j in range(4):
            terminal={}
            for k,x in rows.items():
                g=x['seasonal'][j]
                d=g['storage_start']+sum(g[a] for a in ['external','upstream','dry_runoff','lake_rain'])-sum(g[a] for a in ['lake_evap','seepage','overflow'])-g['storage_end']
                maxerr=max(maxerr,abs(d));count+=1;assert abs(d)<1e-8
                assert -1e-12<=g['min_volume']<=g['storage_end']<=g['max_volume']<=cap[k]+1e-9
                if j:assert abs(g['storage_start']-x['seasonal'][j-1]['storage_end'])<1e-10
                assert abs(g['upstream']-sum(y['seasonal'][j]['overflow'] for a,y in rows.items() if routes[a]==k))<1e-8
                if routes[k] not in rows:terminal[routes[k]]=terminal.get(routes[k],0.)+g['overflow']
            assert terminal.keys()==run['network_final_seasons'][j]['terminal_outflow'].keys()
            assert all(abs(v-run['network_final_seasons'][j]['terminal_outflow'][k])<1e-8 for k,v in terminal.items())
            err=run['network_final_seasons'][j]['network_residual_km3'];maxerr=max(maxerr,abs(err));assert abs(err)<1e-8
large,small=sets
result={'status':'water-accounting PASS; physical lake level, ecology, and ice NOT validated','site_season_ledgers_checked':count,'max_residual_km3':maxerr,'large_count':large['site_count'],'large_all_scenario_site_stable_count':sum(a['all_runs_site_stable'] for a in large['comparison']),'large_class_agreement_count':sum(a['class_robust'] for a in large['comparison']),'shallow_count':small['site_count'],'shallow_scenario_dependent_count':sum(not a['class_robust'] for a in small['comparison']),'polar_excluded_count':len(large['excluded_polar']),'existing_mask_count':json.load(open(P/'existing-water-review.json'))['existing_count']}
(P/'validation.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
