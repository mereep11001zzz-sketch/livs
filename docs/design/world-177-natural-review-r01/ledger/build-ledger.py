#!/usr/bin/env python3
import argparse,csv,hashlib,json
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,default=Path(__file__).parent);a=p.parse_args();s=a.source;o=a.out;o.mkdir(parents=True,exist_ok=True)
def read(n):return json.loads((s/n).read_text())
def tbl(n):return list(csv.DictReader((s/n).open(encoding='utf-8-sig')))
def save(n,v):(o/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def writecsv(n,r):
 with (o/n).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
def sha(x):return hashlib.sha256(x).hexdigest()
checks=[]
def check(k,v):checks.append({'check':k,'pass':bool(v)});assert v,k
z=np.load(s/'territorial-allocation-candidate.npz');g=z['territorial_index_candidate'];l=z['physical_land_candidate'];st=z['allocation_status']
pops=np.load(s/'population-candidate.npz');u=pops['urban_population'];r=pops['rural_population']
ids=tbl('stable-country-ids.csv');pop={v['raw_id']:v for v in tbl('country-grid-summary.csv')};h=read('hubs.json');cand=read('recommended-country-candidates.json');sm=tbl('source-mapping.csv');mp=read('stable-id-mapping.json')
check('source shape/dtype',g.shape==l.shape==st.shape==u.shape==r.shape==(1500,3000) and g.dtype==np.uint16 and st.dtype==np.uint8 and l.dtype==np.bool_)
check('old 172 IDs exact',len(ids)==len(pop)==172 and {v['country_id'] for v in ids}==set(pop) and {int(v['stable_grid_index']) for v in ids}==set(range(1,173)))
check('old country codes match W105',all(int(v['stable_grid_index'])==int(pop[v['country_id']]['country_grid_index']) for v in ids))
check('old physical land matches nonzero index',np.array_equal(l,g>0))
check('five candidate refs exact',[v['reference'] for v in cand]==['OMN','ARE','KWT','QAT','PSX'])
check('stable new IDs absent from existing grid',not np.isin(g,np.arange(175,180)).any())
check('W106 pending counts',int((st==2).sum())==4043 and int((st==6).sum())==697)
g2=g.copy();st2=st.copy();new=[];masks=[]
for k,v in enumerate(cand):
 ix=175+k;cid='P'+str(143+k);old=v['W106_numeric_pending_code'];m=(g==old)&(st==2)
 check(cid+' prior count and code',int(m.sum())==v['land_cells'] and np.array_equal(m,g==old))
 check(cid+' candidate new land and no represented population',l[m].all() and not u[m].any() and not r[m].any())
 g2[m]=ix; st2[m]=3;masks.append(m)
 new.append({'country_id':cid,'stable_grid_index':ix,'reference_code':v['reference'],'new_name_ja':v['country_name_ja'],'new_name_en':v['country_name_en'],'capital_candidate_ja':v['capital_candidate_ja'],'capital_reference':v['capital_reference'],'W106_numeric_pending_code':old,'W106_pending_token':v['W106_pending_token'],'W107_candidate_alias':v['provisional_independent_id'],'W107_autonomous_alternative_alias_only':v['provisional_autonomous_region_id'],'comparison_budget_population':v['conditional_reference_budget_population'],'comparison_budget_urban':v['conditional_urban_70pct_comparison'],'comparison_budget_rural':v['conditional_rural_30pct_comparison'],'new_natural_25pct_input':None,'live_population':None,'capacity':None,'land_cells':v['land_cells'],'area_km2':v['area_km2'],'count_baseline_selected':True,'country_footprint_status':'candidate_only_not_final_border','final_border_adopted':False})
chg=g!=g2
check('remap exactly 4043 formerly pending cells',int(chg.sum())==4043 and np.array_equal(chg,st==2))
check('status 3 reserved for remapped candidate only',np.array_equal(st2==3,chg) and not (st==3).any())
check('old 1..172 and special 173/174 same',np.array_equal(g[(g>=1)&(g<=174)],g2[(g>=1)&(g<=174)]))
check('untouched status',np.array_equal(st2[~chg],st[~chg]))
check('remaining detached 697 cells bytewise preserved',int((st2==6).sum())==697 and np.array_equal(g2[st==6],g[st==6]) and np.array_equal(st2==6,st==6))
check('physical land unchanged',np.array_equal(g2>0,l))
check('special 173/174 counts unchanged',[(g==i).sum() for i in (173,174)]==[(g2==i).sum() for i in (173,174)])
check('input W105 population 5e8',int(u.sum())==350000000 and int(r.sum())==150000000)
check('all W105 hubs remain same grid country',len(h)==397 and len({x['hub_id'] for x in h})==397 and all(g.flat[x['cell_id']]==g2.flat[x['cell_id']] and int(pop[x['country_id']]['country_grid_index'])==g2.flat[x['cell_id']] for x in h))
check('all 177 country codes distinct from actual pending codes',len(set(v['country_id'] for v in ids+new))==177 and not np.isin(g2[st2==6],np.arange(175,180)).any())
check('comparison separate reference budget sums',sum(v['comparison_budget_population'] for v in new)==1362179 and all(v['comparison_budget_population']==v['comparison_budget_urban']+v['comparison_budget_rural'] for v in new))
# vectorize country metadata, retaining only old baseline represented population
counts=np.bincount(g2.ravel());us=np.bincount(g2.ravel(),weights=u.ravel());rs=np.bincount(g2.ravel(),weights=r.ravel())
hubcounts={k:0 for k in pop}
for x in h:hubcounts[x['country_id']]+=1
rows=[]
for v in ids:
 ix=int(v['stable_grid_index']);cid=v['country_id'];pp=pop[cid];check(cid+' population and old ID match source',int(us[ix])==int(pp['urban']) and int(rs[ix])==int(pp['rural']))
 rows.append({'country_id':cid,'stable_grid_index':ix,'name_ja':pp['name_ja'],'reference_codes':json.loads(v['W70_reference_codes']),'W108_land_cells_candidate':int(counts[ix]),'W108_area_km2_candidate':round(int(counts[ix])*4.363323129985824,3),'W105_grid_population_unchanged':int(us[ix]+rs[ix]),'W105_grid_urban_unchanged':int(us[ix]),'W105_grid_rural_unchanged':int(rs[ix]),'W105_hubs_unchanged':hubcounts[cid],'W107_reference_budget_population_comparison':None,'W107_reference_budget_urban_comparison':None,'W107_reference_budget_rural_comparison':None,'live_population':None,'new_natural_25pct_input':None,'actual_capacity':None,'capital_candidate':None,'old_W107_alias':None,'country_count_design_baseline':True,'border_status':'W106_existing_candidate_preserved_not_final','accepted_final_border':False})
for v in new:
 ix=v['stable_grid_index'];check(v['country_id']+' new region actual grid counts exact',int(counts[ix])==v['land_cells'] and int(us[ix]+rs[ix])==0)
 rows.append({'country_id':v['country_id'],'stable_grid_index':ix,'name_ja':v['new_name_ja'],'reference_codes':[v['reference_code']],'W108_land_cells_candidate':int(counts[ix]),'W108_area_km2_candidate':round(int(counts[ix])*4.363323129985824,3),'W105_grid_population_unchanged':0,'W105_grid_urban_unchanged':0,'W105_grid_rural_unchanged':0,'W105_hubs_unchanged':0,'W107_reference_budget_population_comparison':v['comparison_budget_population'],'W107_reference_budget_urban_comparison':v['comparison_budget_urban'],'W107_reference_budget_rural_comparison':v['comparison_budget_rural'],'live_population':None,'new_natural_25pct_input':None,'actual_capacity':None,'capital_candidate':v['capital_candidate_ja'],'old_W107_alias':v['W107_candidate_alias'],'country_count_design_baseline':True,'border_status':'W108_4043_remapped_design_cells_not_final','accepted_final_border':False})
check('177 rows and global population and hubs sums',len(rows)==177 and sum(x['W105_grid_population_unchanged'] for x in rows)==500000000 and sum(x['W105_hubs_unchanged'] for x in rows)==397)
# Old W106 source mapping includes reserved temporary codes even when the code does not occur in raster.
# Do not carry the full W106 temp numeric namespace into W108; only eight detached labels occur.
pending_idx=sorted(np.unique(g2[st2==6]).tolist());pending_map=[]
for ix in pending_idx:
 vv=[v for v in sm if int(v['temporary_numeric_code'])==ix];check('pending code '+str(ix)+' unique mapped and no stable conflict',len(vv)==1 and ix>=180)
 pending_map.append({'W108_current_detached_numeric_code':ix,'W106_pending_token':vv[0]['pending_token'],'reference_code':vv[0]['reference_code'],'cells':int((g2==ix).sum()),'future_pending_namespace_min':1000,'status':'detached_reference_unassigned_not_country'})
check('pending labels count and sum',len(pending_map)==8 and sum(v['cells'] for v in pending_map)==697)
inactive_conflicts=[v for v in sm if 175<=int(v['temporary_numeric_code'])<=179];check('historical source-mapping conflicts not raster',len(inactive_conflicts)==5 and all(not (g==int(v['temporary_numeric_code'])).any() for v in inactive_conflicts))
rr,cc=np.nonzero(chg);np.savez_compressed(o/'territory-remap-sparse.npz',rows=rr.astype(np.int16),cols=cc.astype(np.int16),old_index=g[chg],new_index=g2[chg],old_status=st[chg],new_status=st2[chg])
np.savez_compressed(o/'territorial-allocation-candidate.npz',territorial_index_candidate=g2,physical_land_candidate=l,allocation_status=st2)
sp=np.load(o/'territory-remap-sparse.npz');re=g.copy();rest=st.copy();re[sp['rows'],sp['cols']]=sp['new_index'];rest[sp['rows'],sp['cols']]=sp['new_status'];check('sparse reconstruction exact',np.array_equal(re,g2) and np.array_equal(rest,st2))
re=np.load(o/'territorial-allocation-candidate.npz');check('full npz reload exact',np.array_equal(re['territorial_index_candidate'],g2) and np.array_equal(re['physical_land_candidate'],l) and np.array_equal(re['allocation_status'],st2))
save('new-country-stable-mapping.json',new);writecsv('new-country-stable-mapping.csv',new);save('country-ledger-177.json',rows);writecsv('country-ledger-177.csv',[dict(v,reference_codes=';'.join(v['reference_codes'])) for v in rows])
save('numeric-namespace-contract.json',{'stable_existing':'1..172','reserved_special':'173 C7; 174 unresolved islands','stable_new':'175..179','water_unassigned':0,'W106_historical_only_conflicting_pending_codes':[{'old_numeric_code':v['temporary_numeric_code'],'old_token':v['pending_token'],'status':'historical unused code; must not decode W108 by W106 dictionary'} for v in inactive_conflicts],'W108_active_detached_preserved':pending_map,'new_future_pending_codes_min':1000,'allocation_status':{'0':'unchanged original','1':'W106 existing-country addition candidate','2':'W106 new-reference pending (none in W108)','3':'W108 new-country design baseline allocation candidate','6':'W106 detached pending, unchanged'},'decode_memento':'always version schema with raster; W106 and W108 mappings not interchangeable'})
save('validation.json',{'fixed_commit':'cf3abd30e421bc55b65c8f9bdc6d8bc75b6976e3','count':len(checks),'all_pass':all(x['pass'] for x in checks),'checks':checks,'source_sha256':{f.name:sha(f.read_bytes()) for f in s.glob('*') if f.is_file() and not f.name.endswith('.tmp')},'old_territory_array_decoded_sha256':sha(g.tobytes()),'new_territory_array_decoded_sha256':sha(g2.tobytes()),'physical_land_decoded_sha256':sha(l.tobytes()),'new_status_decoded_sha256':sha(st2.tobytes()),'unchanged_W105_urban_decoded_sha256':sha(u.tobytes()),'unchanged_W105_rural_decoded_sha256':sha(r.tobytes()),'reference_budget_total':1362179,'new_regions_live_population':None,'pop_grid_changed':False,'hub_position_changed':False,'new_country_count':177,'final_border_adopted':False})
print('PASS',len(checks),'new IDs',[(v['country_id'],v['stable_grid_index'],v['land_cells']) for v in new])
