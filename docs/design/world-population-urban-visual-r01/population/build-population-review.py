from pathlib import Path
from collections import defaultdict,Counter
import csv,gzip,json,hashlib,math,sys
here=Path(__file__).parent
base=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp/livs-w101-integration/country-source/docs/design')
w101=Path(sys.argv[2]) if len(sys.argv)>2 else Path('/tmp/livs-w101-country/country-ledger.json.gz')
inp=json.loads((here/'reference-population-input.json').read_text())
total=500_000_000; U=350_000_000
def tab(p):
 with (base/p).open() as f:return list(csv.DictReader(f,delimiter='\t'))
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
input_checks={}
for p,sha in inp['fixed_blob_shas'].items():
 if (base/p).exists():input_checks[p]=blob((base/p).read_bytes())==sha
assert len(input_checks)>=5 and all(input_checks.values()),input_checks
p={r['id']:r for r in tab('world-population-r01/country-populations.tsv')}
city={r['id']:r for r in tab('world-cities-r01/countries.tsv')}
hubs=tab('world-cities-r01/urban-centers.tsv')
prot={r['id']:r for r in tab('world-nations-r01/nation-prototypes.tsv')}
atlas={r['id']:r for r in json.loads((base/'world-borders-r01/atlas-review.json').read_text())['territories']}
with gzip.open(w101,'rt') as f: ledger=json.load(f)
w={r['country_id']:r for r in ledger['rows']}
ids=sorted(p)
assert len(ids)==172 and set(ids)==set(city)==set(atlas)==set(w)
old={k:int(p[k]['population']) for k in ids}; urban={k:int(city[k]['urban_population']) for k in ids}
assert sum(old.values())==total and sum(urban.values())==U
for k in ids:
 assert w[k]['people']['population_candidate']==old[k] and w[k]['people']['urban_candidate']==urban[k]
 assert abs(float(p[k]['land_km2'])-float(w[k]['geography']['land_km2']))<.01
assert len(hubs)==356
# Allocate integer totals deterministically with equal-fraction ties by raw ID.
def lrem(weights,T):
 s=sum(weights.values());assert s>0
 e={k:v/s*T for k,v in weights.items()}
 out={k:math.floor(v) for k,v in e.items()}
 n=T-sum(out.values())
 for k in sorted(e,key=lambda k:(-(e[k]-out[k]),k))[:n]:out[k]+=1
 assert sum(out.values())==T
 return out
refs={k:[] for k in ids}; bycode=defaultdict(list)
for k,a in atlas.items():
 for f in a['reference_footprints']:bycode[f['code']].append((k,f['cells']))
# Exact code mapping, group shared-code totals before allocation. No WDI aggregates used.
wb=inp['values']; ext={r['code']:r for r in inp['external_disjoint']}
used={}
def attach(k,source,qty,method,source_url=None):
 refs[k].append({'benchmark_source':source,'quantity_proxy':qty,'allocation_method':method,'source_url':source_url or inp['url']})
def use(code,wbcode=None):
 c=wbcode or code
 val=wb.get(c,{}).get('value')
 if val is None:return
 used[c]=val
 members=bycode[code]
 if len(members)==1:
  k,_=members[0];attach(k,c,val,'one mapped footprint code (not population estimate of LIVS)')
 else:
  # Matching country divisions were authored in atlas; split aggregate once. No personal data estimates.
  areas=sum(n for k,n in members);pop=sum(old[k] for k,n in members)
  for k,n in members:
   share=.5*n/areas+.5*old[k]/pop
   attach(k,c,val*share,'shared source total split 50% atlas cell share +50% W72 natural_population share; no subnational actual estimate')
# separately handle France, Somalia, uncertain/unavailable codes.
# P063 maps ISR to one 4.363 km² cell only. Exclude the whole national benchmark
# until territory extent is reconciled, preserving baseline reference proxy for that candidate.
excluded={'ISR','FRA','SOL','SOM','CYN','CYP','NONE','ATF','FLK','SAH','TWN','KOS','SDS'}
for code in sorted(bycode):
 if code not in excluded:use(code)
use('KOS','XKX');use('SDS','SSD')
for code,k in [('FRA_METRO','P032'),('FRA_GUYANE','P140'),('TWN','P108')]:
 e=ext[code];used[code]=e['value'];attach(k,code,e['value'],e['scope'],e['url'])
# SOM source coverage cannot be proven conceptually equivalent to separate fictional counterpart.
# Treat SOM + SOL jointly as one demographic proxy, split once; no recognition or legal assertion.
members=bycode['SOM']+bycode['SOL'];v=wb['SOM']['value'];used['SOM']=v;area=sum(n for k,n in members);pop=sum(old[k] for k,n in members)
for k,n in members:attach(k,'SOM',v*(.5*n/area+.5*old[k]/pop),'SOM/SOL pooled geographic proxy; 50% cell +50% baseline split; statistical extent uncertain')
# Cyprus CYN/CYP combined territorial candidate. Do not use partial/conditional indicators as whole-island population.
# Unmatched rows deliberately kept baseline reference mass; no fabricated population references.
missing=[k for k in ids if not refs[k]]
rawref={k:sum(x['quantity_proxy'] for x in refs[k]) for k in ids if refs[k]}
covered=sum(rawref.values());assert abs(covered-sum(used.values()))<1
reserved=sum(old[k] for k in missing)
benchmark={**lrem(rawref,total-reserved),**{k:old[k] for k in missing}}
assert sum(benchmark.values())==total
areaweight=lrem({k:int(p[k]['usable_cells']) for k in ids},total)
natural=lrem({k:.65*old[k]+.35*areaweight[k] for k in ids},total)
def mix(a):return lrem({k:a*benchmark[k]+(1-a)*natural[k] for k in ids},total)
# Global urban target retains relative order of country-level historical candidate urban share.
# Shift odds by a single factor, bisect then allocate residual integer shares; no new facilities assumed.
def urban_new(pop):
 oldrate={k:urban[k]/old[k] for k in ids}
 def q(x):return {k:pop[k]*(x*oldrate[k]/(1-oldrate[k]+x*oldrate[k])) for k in ids}
 lo,hi=0,100
 for i in range(100):
  mi=(lo+hi)/2
  if sum(q(mi).values())>U:hi=mi
  else:lo=mi
 e=q((lo+hi)/2)
 out=lrem(e,U)
 assert all(0<=out[k]<=pop[k] for k in ids)
 return out,(lo+hi)/2
scenario={'baseline':old,'nature_smoothed':natural,'balanced50':mix(.5),'recommended75':mix(.75),'reference_only_diagnostic':benchmark}
urb={'baseline':urban};factors={}
for k,v in scenario.items():
 if k!='baseline':urb[k],factors[k]=urban_new(v)
out=[]
hb=defaultdict(list)
for h in hubs:hb[h['country_id']].append(h)
for k in ids:
 n=old[k];m=scenario['recommended75'][k];cu=urb['recommended75'][k]; u=urban[k]; wr=w[k];t=p[k]; c=city[k]; land=float(t['land_km2']); usable=int(t['usable_cells']);rain=int(t['rainfed_cells']);water=int(t['water_context_cells']);coast=int(t['coastal_context_cells']); cells=int(wr['geography']['land_cells']);density=m/land; ratios=(rain/cells,water/cells,coast/cells)
 urban_footprint=wr['economy']['landuse_candidate_km2'].get('urban_footprint')
 flags=[]
 if not refs[k]:flags.append('no_disjoint_demographic_reference')
 if k=='P063':flags.append('one_cell_reference_extent_mismatch_geometry_blocker')
 if ratios[0]<.05:flags.append('rainfed_potential_below_5pct_review_climate_soil')
 if ratios[1]<.01:flags.append('water_context_below_1pct_supply_unverified')
 if coast==0:flags.append('no_coastal_context_not_barrier_to_trade')
 if m/n>=2:flags.append('country_population_increase_ge_2x')
 if m/n<=.5:flags.append('country_population_decrease_le_half')
 if cu/u>=2:flags.append('urban_demand_more_than_2x_review_new_hubs')
 if cu/u<=.5:flags.append('urban_demand_less_than_half_review_existing_hubs')
 if density>=500:flags.append('high_geographic_density_ge_500_review_land')
 if density<=10:flags.append('low_geographic_density_le_10_review_settlement')
 if any(h['river_or_lake_context']!='True' for h in hb[k]):flags.append('existing_hub_water_context_missing')
 row={'raw_id':k,'name_ja':c['country_ja'],'name_status':'W73 provisional alias','reference_footprints':atlas[k]['reference_footprints'],'baseline_population':n,'baseline_urban':u,'baseline_rural':n-u,'candidate_population':m,'candidate_urban':cu,'candidate_rural':m-cu,'country_population_delta':m-n,'urban_delta':cu-u,'candidate_population_ratio':round(m/n,6),'candidate_urban_ratio':round(cu/u,6),'area_km2':land,'land_cells':cells,'usable_cells':usable,'rainfed_cells':rain,'water_context_cells':water,'coastal_context_cells':coast,'rainfed_pct':round(ratios[0]*100,4),'water_context_pct':round(ratios[1]*100,4),'coastal_context_pct':round(ratios[2]*100,4),'baseline_density_per_km2':float(t['density_per_km2']),'candidate_density_per_km2':round(density,3),'W72_sensitivity_alt_low_label':int(t['sensitivity_low']),'W72_sensitivity_alt_high_label':int(t['sensitivity_high']),'baseline_hub_count':int(c['hub_count']),'baseline_hub_ids':[v['hub_id'] for v in hb[k]],'candidate_avg_urban_per_old_hub_diagnostic_only':round(cu/len(hb[k]),3),'baseline_avg_urban_per_old_hub':round(u/len(hb[k]),3),'W88_urban_footprint_km2_candidate_not_actual':urban_footprint,'candidate_population_per_W88_urban_footprint_diagnostic':round(cu/urban_footprint,3) if urban_footprint else None,'benchmark_references':refs[k],'benchmark_proxy_population_raw':rawref.get(k),'benchmark_normalized_population':benchmark[k],'nature_smoothed_population':natural[k],'balanced50_population':scenario['balanced50'][k],'balanced50_urban':urb['balanced50'][k],'nature_smoothed_urban':urb['nature_smoothed'][k],'reference_only_urban':urb['reference_only_diagnostic'][k],'W69_history_candidate':prot.get(k,{}).get('history_context'),'W69_economy_direction_candidate':prot.get(k,{}).get('economic_direction'),'flags':flags,'status':'comparison_candidate_not_adopted; geography and existing hubs unchanged, actual food/water/urban capacity not verified'}
 out.append(row)
checks={'172_identical_ids':len(out)==len(ids)==172,'all_scenarios_total500m':all(sum(v.values())==total for v in scenario.values()),'all_scenarios_urban350m':all(sum(v.values())==U for v in urb.values()),'all_scenarios_urban_rural_nonnegative':all(all(v[k]>=urb[s][k]>=0 and v[k]>0 for k in ids) for s,v in scenario.items()),'all_baseline_country_population_matches_W101':all(w[r['raw_id']]['people']['population_candidate']==r['baseline_population'] for r in out),'all_baseline_city_matches_W101':all(w[r['raw_id']]['people']['urban_candidate']==r['baseline_urban'] for r in out),'unchanged_356_hubs':sum(r['baseline_hub_count'] for r in out)==356,'exact_528_demand_zone_count':sum(len(w[k]['people']['zone_ids']) for k in ids)==528,'all_fixed_blob_matches':all(input_checks.values()),'no_double_benchmark_reference_totals':abs(covered-sum(used.values()))<1,'france_disjoint_not_aggregate':not 'FRA' in used and {'FRA_METRO','FRA_GUYANE'}<=set(used),'no_adoption':all(r['status'].startswith('comparison_candidate_not_adopted') for r in out)}
assert all(checks.values())
summ={'counts':{'rows':172,'matched_proxy_countries':172-len(missing),'no_disjoint_reference':missing,'distinct_reference_codes_used':len(used),'fallback_population_reserved_in_benchmark':reserved},'world_scenario_totals':{s:{'pop':sum(v.values()),'urban':sum(urb[s].values()),'rural':sum(v.values())-sum(urb[s].values())} for s,v in scenario.items()},'urban_odds_multipliers':factors,'flags_count':dict(Counter(f for r in out for f in r['flags'])),'checks':checks,'source_blob_checks':input_checks,'w101_ledger_sha256_gzip':hashlib.sha256(w101.read_bytes()).hexdigest(),'reference_raw_total':covered,'used_reference_source_total':sum(used.values()),'status':'comparison only, no population or capacity adoption'}
(here/'validation.json').write_text(json.dumps(summ,ensure_ascii=False,indent=2)+'\n')
(here/'country-comparison.json').write_text(json.dumps({'version':'WORLD104-population-audit-v1','reference':inp['url'],'scenario_description':'75% normalized demographic proxy +25% natural-smoothed (65% W72 population/35% usable area); comparison, no actual revised population or city capacity','summary':summ,'rows':out},ensure_ascii=False,indent=2)+'\n')
with (here/'country-comparison.csv').open('w',encoding='utf-8-sig',newline='') as f:
 writer=csv.DictWriter(f,fieldnames=list(out[0]));writer.writeheader()
 for r in out:writer.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in r.items()})
print(json.dumps(summ,ensure_ascii=False,indent=2))
for k in ['N10','P032','P140','N08','N06','N26','N28','N29','N20','N23']:
 r=next(r for r in out if r['raw_id']==k);print(k,r['name_ja'],r['baseline_population'],r['candidate_population'],r['candidate_urban'],r['benchmark_normalized_population'],r['flags'])
