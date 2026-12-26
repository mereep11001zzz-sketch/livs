#!/usr/bin/env python3
"""WORLD107 conditional comparison. Supply exact immutable source files as --source."""
import argparse,csv,json,hashlib,itertools,math,collections
from pathlib import Path
from fractions import Fraction
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,default=Path(__file__).parent);a=p.parse_args();s=a.source;o=a.out;o.mkdir(exist_ok=True,parents=True)
def table(f):return list(csv.DictReader((s/f).open(encoding='utf-8-sig')))
def read(f):return json.loads((s/f).read_text())
def save(f,v): (o/f).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def writecsv(f,rows):
 with (o/f).open('w',encoding='utf-8-sig',newline='') as fh:
  w=csv.DictWriter(fh,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def lrem(weights,total):
 weights={k:Fraction(v) for k,v in weights.items()};den=sum(weights.values());assert den>0 and total>=0
 q={k:v*total/den for k,v in weights.items()}; x={k:int(v) for k,v in q.items()}
 for k in sorted(q,key=lambda k:(-(q[k]-x[k]),k))[:total-sum(x.values())]:x[k]+=1
 assert sum(x.values())==total
 return x
def rounded(x):return int(x+Fraction(1,2))
checks=[]
def check(label,ok):
 checks.append({'check':label,'pass':bool(ok)});assert ok,label
srcs=['source-mapping.csv','added-components.csv','stable-country-ids.csv','reference-population-input.json','country-comparison.csv','country-grid-summary.csv','hubs.json']
manifest={f:hashlib.sha256((s/f).read_bytes()).hexdigest() for f in srcs}
M={r['reference_code']:r for r in table('source-mapping.csv')}; C=table('added-components.csv'); I={r['country_id']:r for r in table('stable-country-ids.csv')};W={r['raw_id']:r for r in table('country-comparison.csv')};B={r['raw_id']:r for r in table('country-grid-summary.csv')};H=read('hubs.json');P=read('reference-population-input.json')
codes=['OMN','ARE','KWT','QAT','PSX']; refcodes={k:k if k!='PSX' else 'PSE' for k in codes}
check('172 stable identifiers reconcile',len(I)==len(B)==len(W)==172 and I.keys()==B.keys()==W.keys())
check('stable numeric IDs 1..172 unchanged',sorted(int(v['stable_grid_index']) for v in I.values())==list(range(1,173)) and all(v['stable_grid_index']==B[k]['country_grid_index'] for k,v in I.items()))
check('all 397 old hub IDs and locations present',len(H)==397 and len({h['hub_id'] for h in H})==397 and all(h['country_id'] in I for h in H))
for col,total in [('population',500_000_000),('urban',350_000_000),('rural',150_000_000)]:check('W105 baseline '+col,sum(int(r[col]) for r in B.values())==total)
check('W105 per-country urban/rural exact',all(int(r['population'])==int(r['urban'])+int(r['rural']) for r in B.values()))
check('W104 to W105 per-country totals reconcile',all(int(r['population'])==int(W[k]['candidate_population']) and int(r['urban'])==int(W[k]['candidate_urban']) for k,r in B.items()))
components={k:[r for r in C if r['reference_code']==k and r['reason']=='unmapped_source_reference_pending_new_identity_review'] for k in codes}
cells={k:sum(int(r['count']) for r in components[k]) for k in codes}
check('five recovered pending refs exactly',cells=={'OMN':2954,'ARE':780,'KWT':137,'QAT':125,'PSX':47})
check('4043 unassigned new-reference cells sum',sum(cells.values())==4043)
pending=[r for r in C if int(r['status_code'])!=1];detached=[r for r in pending if r not in sum(components.values(),[])]
check('697 detached cells kept separate',sum(int(r['count']) for r in detached)==697)
check('pending temporary codes distinct from stable IDs',all(int(M[k]['temporary_numeric_code'])>174 for k in codes))
popref={k:int(P['values'][refcodes[k]]['value']) for k in codes}
check('W104 2024 source contains five positive reference values',all(v>0 for v in popref.values()) and '2024' in P['source'])
rawsum=sum(Fraction(r['benchmark_proxy_population_raw']) for r in W.values() if r['benchmark_proxy_population_raw'])
reserve_ids=[k for k in W if not W[k]['benchmark_proxy_population_raw']]
reserve=sum(int(W[k]['baseline_population']) for k in reserve_ids)
check('reference mass exact',abs(rawsum-8075800222)<Fraction(1,1000) and len(reserve_ids)==7)
# Retain old W105 baseline unaffected; size a conditional additional-place budget from the 75% reference
# pool. Exclude W104's reserve IDs (including P063) from funding. 25% new-place natural input unknown,
# so does not contribute any numerical population. Nothing here changes a grid or a hub.
budget=rounded(Fraction(3,4)*(500_000_000-reserve)*sum(popref.values())/(rawsum+sum(popref.values())))
new=lrem(popref,budget);newu=lrem(new,rounded(Fraction(7,10)*budget));newr={k:new[k]-newu[k] for k in codes}
oldU={k:int(r['urban']) for k,r in B.items() if k not in reserve_ids};oldR={k:int(r['rural']) for k,r in B.items() if k not in reserve_ids}
debitU=lrem(oldU,sum(newu.values()));debitR=lrem(oldR,sum(newr.values()))
oldrows=[]
for k in I:
 bu=int(B[k]['urban']);br=int(B[k]['rural']); du=debitU.get(k,0);dr=debitR.get(k,0)
 oldrows.append({'country_id':k,'stable_grid_index':int(I[k]['stable_grid_index']),'W105_population':bu+br,'W105_urban':bu,'W105_rural':br,'conditional_population':bu+br-du-dr,'conditional_urban':bu-du,'conditional_rural':br-dr,'population_budget_debit':du+dr,'autonomous_host_addition':None,'grid_population_updated':False})
check('nonnegative conditional old totals',all(r['conditional_urban']>=0 and r['conditional_rural']>=0 for r in oldrows))
check('W104 seven fallback IDs protected',all(r['population_budget_debit']==0 for r in oldrows if r['country_id'] in reserve_ids))
check('conditional world totals 500m/350m/150m',sum(r['conditional_population'] for r in oldrows)+sum(new.values())==500_000_000 and sum(r['conditional_urban'] for r in oldrows)+sum(newu.values())==350_000_000 and sum(r['conditional_rural'] for r in oldrows)+sum(newr.values())==150_000_000)
area=4.363323129985824
regionrows=[]
for k in codes:
 regionrows.append({'reference':k,'reference_geographic_label':{'OMN':'オマーン','ARE':'アラブ首長国連邦','KWT':'クウェート','QAT':'カタール','PSX':'パレスチナ地域'}[k],'world_bank_statistical_code':refcodes[k],'world_bank_2024_population':popref[k],'W106_pending_token':M[k]['pending_token'],'W106_numeric_pending_code':int(M[k]['temporary_numeric_code']),'provisional_independent_id':'W107-NATION-'+k,'provisional_autonomous_region_id':'W107-REGION-'+k,'historical_or_legal_id':None,'host_country_id_if_autonomous':None,'land_cells':cells[k],'area_km2':round(cells[k]*area,3),'component_count':len(components[k]),'component_min_cell_ids':[int(r['component_min_cell_id']) for r in components[k]],'conditional_reference_budget_population':new[k],'conditional_urban_70pct_comparison':newu[k],'conditional_rural_30pct_comparison':newr[k],'conditional_density_per_km2':round(new[k]/(cells[k]*area),2),'natural_25pct_input':None,'live_population':None,'supply_capacity':None,'city_capacity':None,'actual_region_assignment':None})
scenarios=[]
for bits in itertools.product([0,1],repeat=5):
 indep=[k for k,v in zip(codes,bits) if v];auto=[k for k,v in zip(codes,bits) if not v]
 idx=''.join(map(str,bits))
 row={'case_id':'W107-'+idx,'candidate_country_count':172+len(indep),'independent_refs':indep,'autonomous_refs':auto,'independent_population_budget':sum(new[k] for k in indep),'autonomous_population_budget_unassigned_hosts':sum(new[k] for k in auto),'independent_cells':sum(cells[k] for k in indep),'autonomous_cells_unassigned_hosts':sum(cells[k] for k in auto),'world_population':500_000_000,'world_urban':350_000_000,'world_rural':150_000_000,'preserved_existing_hubs':397,'pending_detached_cells':697,'territory_state_changed':False,'adopted':False}
 check(idx+' disjoint partition',set(indep).isdisjoint(auto) and set(indep+auto)==set(codes))
 check(idx+' equal place headcount and extent',row['independent_population_budget']+row['autonomous_population_budget_unassigned_hosts']==budget and row['independent_cells']+row['autonomous_cells_unassigned_hosts']==4043)
 scenarios.append(row)
check('all 32 cases and 172..177 count distribution',len(scenarios)==32 and collections.Counter(x['candidate_country_count'] for x in scenarios)=={172:1,173:5,174:10,175:10,176:5,177:1})
save('region-ledger.json',regionrows);writecsv('region-ledger.csv',regionrows)
writecsv('old-country-budget-comparison.csv',oldrows)
save('country-count-scenarios.json',scenarios);writecsv('country-count-scenarios.csv',[dict(r,independent_refs=';'.join(r['independent_refs']),autonomous_refs=';'.join(r['autonomous_refs'])) for r in scenarios])
save('detached-cells-retained.json',detached)
save('validation.json',{'all_pass':all(c['pass'] for c in checks),'count':len(checks),'checks':checks,'source_file_sha256':manifest,'fixed_git_commit':'d5083a59b7c8cc122fec9aa89a24b0095597b6e6','population_source':P['source'],'population_url':P['url'],'raw_reference_mass_existing':str(rawsum),'W104_fallback_ids':reserve_ids,'W104_fallback_reserve_population':reserve,'new_reference_budget':budget,'new_urban_budget':sum(newu.values()),'new_rural_budget':sum(newr.values()),'W105_hubs_original_sha256':manifest['hubs.json'],'new_natural_input':None,'host_assignment':None,'conditional_grid_not_created':True})
print('budget',budget,'regional',new,'checks',len(checks),'reserve',reserve)
