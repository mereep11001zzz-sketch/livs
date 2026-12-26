#!/usr/bin/env python3
"""WORLD108 supply sensitivity; candidate only, no natural capacity or population allocation."""
import json, hashlib
from pathlib import Path
from fractions import Fraction
p=Path(__file__).parent
source=p/'W107-country-candidates.json'; geo=p/'W107-geometry.json'
C=json.loads(source.read_text()); G=json.loads(geo.read_text())
def half_up(x): return (2*x.numerator+x.denominator)//(2*x.denominator)
def demand(u,r,a):
    n=u+r
    w=(120*u+80*r)*14; e=(3500*u+2000*r)*14
    f=42*n; t=10*u+3*r
    uf=120*u/10**6; rf=250*r/10**6; fa=n/1000
    return dict(population=n,urban=u,rural=r,density_per_km2=round(n/a,3),water_L_14d=w,wastewater_conditional_L_14d=w*8//10,energy_Wh_14d=e,meal_eq_14d=f,boardings_eq_14d=t,water_daily_L=w/14,energy_mean_MW=e/(24*14*10**6),meals_daily_eq=f/14,boarding_daily_eq=t/14,urban_footprint_comparison_km2=uf,rural_footprint_comparison_km2=rf,agricultural_1000m2_per_person_comparison_km2=fa,combined_land_disjoint_comparison_km2=uf+rf+fa,combined_land_pct=100*(uf+rf+fa)/a,combined_excess_if_disjoint_comparison_km2=max(0,uf+rf+fa-a),actual_capacities={k:None for k in ['water_L_14d','energy_Wh_14d','meal_eq_14d','boarding_eq_14d','housing','agricultural_yield','freight_mass_throughput','port_or_road_rights']},actual_gaps={k:None for k in ['water','energy','food','transport']},required_external_if_zero_local_water_L_14d=w,required_external_if_zero_local_energy_Wh_14d=e,required_external_if_zero_local_food_meal_eq_14d=f)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
keys=['water_L_14d','energy_Wh_14d','meal_eq_14d','boardings_eq_14d']
rows=[]; checks=[]
def ck(k,v):
    checks.append({'check':k,'pass':bool(v)}); assert v,k
for c in C:
    ref=c['reference']; n=c['conditional_reference_budget_population']; u=c['conditional_urban_70pct_comparison']; r=c['conditional_rural_30pct_comparison']; a=c['area_km2']; g=G[ref]
    ck(ref+' base exact',n==u+r and c['natural_25pct_input'] is None and c['live_population'] is None and c['supply_capacity'] is None)
    ck(ref+' geography exact',c['land_cells']==g['cells']==sum(g['component_sizes']))
    scenarios={}
    for label,factor in [('low',Fraction(3,4)),('base',Fraction(1)),('high',Fraction(5,4))]:
        sn=half_up(n*factor); su=half_up(Fraction(sn*u,n)); sr=sn-su
        d=demand(su,sr,a);scenarios[label]=d
        ck(ref+' '+label+' conservation',su+sr==sn and su>=0 and sr>=0 and d['meal_eq_14d']==sn*42)
        ck(ref+' '+label+' demand unknown capacity',all(v is None for v in d['actual_capacities'].values()) and all(v is None for v in d['actual_gaps'].values()))
    base=scenarios['base']; high=scenarios['high']
    ck(ref+' exact W107 baseline',base['population']==n and base['urban']==u and base['rural']==r)
    ck(ref+' monotonic scenarios',all(scenarios['low'][k]<=base[k]<=high[k] for k in keys))
    # Synthetic design stress: infrastructure designed to base 14d demand only and high pressure;
    # full outage of external supplier for 3 days with 2 days' high-demand buffer;
    # hypothetical external share 100%; passenger transport not stockpiled.
    high_growth={k:max(0,high[k]-base[k]) for k in keys}
    outage={k:round(high[k]/14,3) for k in keys[:3]}
    rows.append(dict(ref=ref,livs_name=c['country_name_ja'],candidate_id=c['provisional_independent_id'],area_km2=a,geo=g,scenarios=scenarios,synthetic_growth_14d_unserved_if_base_fixed=high_growth,synthetic_one_day_unserved_if_three_day_external_only_outage_two_day_buffer=outage,no_capacity_measured=True,current_allocated_new_grid_population=0))
ck('fixed five candidate total',sum(x['scenarios']['base']['population'] for x in rows)==1362179)
ck('fixed geography total',sum(x['geo']['cells'] for x in rows)==4043)
ck('global demand coefficients agree W105',demand(350000000,150000000,1)['water_L_14d']==756000000000 and demand(350000000,150000000,1)['energy_Wh_14d']==21350000000000 and demand(350000000,150000000,1)['meal_eq_14d']==21000000000 and demand(350000000,150000000,1)['boardings_eq_14d']==3950000000)
ck('no geography allocation / baseline population grid change',all(x['current_allocated_new_grid_population']==0 and x['no_capacity_measured'] for x in rows))
out=dict(schema='W108-supply-stress-r01',source_commit='cf3abd30',source_hashes={source.name:digest(source),geo.name:digest(geo)},world_count_basis=177,source_world_pop_grid_unchanged=500000000,stress_not_global_renormalized=True,population_sensitivity_factors={'low':0.75,'base':1,'high':1.25},natural25_input=None,units='14 WORLD days; energy mean MW assumes 24 world hours/day only, not physical real time',rows=rows,totals={s:{k:sum(x['scenarios'][s][k] for x in rows) for k in ['population','urban','rural']+keys} for s in ['low','base','high']},checks=checks,passed=sum(x['pass'] for x in checks),adopted=False,implementation=False)
(p/'supply-stress.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print('checks',len(checks),'passed',out['passed'])
for x in rows:
    b=x['scenarios']['base']; print(x['ref'],b['population'],b['water_L_14d'],b['energy_Wh_14d'],b['meal_eq_14d'],b['boardings_eq_14d'],round(b['combined_land_pct'],1),round(x['scenarios']['low']['combined_land_pct'],1),round(x['scenarios']['high']['combined_land_pct'],1),x['synthetic_growth_14d_unserved_if_base_fixed'])

