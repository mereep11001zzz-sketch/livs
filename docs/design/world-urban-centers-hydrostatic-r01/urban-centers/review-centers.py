import json,pathlib,numpy as np,csv,hashlib
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
r=json.load(open('urban-center-ledger.json'));s=json.load(open('urban-center-summary.json'));site=json.load(open('../w121-sites/site-independent-review.json'));imp={x['hub_id'] for x in site['comparative_status'] if x['status'].startswith('geometry_gate')}
dual=[x for x in r if x['candidate_cell_id'] is not None];rows=[]
for x in dual:
 ref=x['local_reference_urban_union40km'];d={};cand={}
 for n in ['K5','Hstrict']:
  a=x['coverage'][n];d[n]=[a[g]['dual_increment_best_single']['20']['urban'] for g in ['6','12']];cand[n]=[a[g]['candidate_single']['20']['urban']-a[g]['old_single']['20']['urban'] for g in ['6','12']]
  assert all(a[g]['dual'][b]['urban']>=max(a[g]['candidate_single'][b]['urban'],a[g]['old_single'][b]['urban']) for g in ['6','12'] for b in ['10','20','40'])
 strong=lambda z:all(v>=max(1000,.05*ref) for v in z)
 partial=lambda z:any(v>=max(1000,.05*ref) for v in z)
 if strong(d['K5']) and strong(d['Hstrict']):status='dual_robust_both_terrains'
 elif partial(d['K5']) or partial(d['Hstrict']):status='dual_conditional_needs_history_facilities'
 elif strong(cand['Hstrict']):status='candidate_service_improves_fixed_without_material_extra_dual; preserve_old_inhabited'
 else:status='retain_fixed_default_or_unresolved_no_material_service_gain'
 rows.append({'hub_id':x['hub_id'],'geometry_improvement_W121':x['hub_id'] in imp,'status':status,'local_reference_urban_union40':ref,'dual_increment_best_single_20km_6_12':d,'candidate_minus_old_20km_6_12':cand,'actual_center_move_adopted':False,'historic_type':'unknown'})
counts={k:sum(x['status']==k for x in rows) for k in sorted({x['status'] for x in rows})}
# Negative cases explicitly: 50 K5 old singles all each contain exactly only old cell at all tested limits (same-owner exits >12).
# Three focus cases no admissible W121 alternate; no forcing centers or expanding territory.
old_isolated=[x['hub_id'] for x in dual if all(x['coverage']['K5'][g]['old_single'][b]['cells']==1 for g in ['6','12'] for b in ['10','20','40'])]
assert len(old_isolated)==50
negative=[x['hub_id'] for x in r if x['focus'] and x['candidate_cell_id'] is None];assert len(negative)==3
# Aggregate coverage uses disjoint catchments and union, not sum of dual centers. Verify exact counts and population ceilings.
for n in ['K5','Hstrict']:
 for g in ['6','12']:
  for b in ['10','20','40']:
   for t in ['urban','rural','cells']:
    for m in ['old_single','candidate_single','dual']:
     assert sum(x['coverage'][n][g][m][b][t] for x in dual)==s['focus50_matched_aggregate'][n][g][b][m][t]
    assert all(x['coverage'][n][g]['dual'][b][t]<=x['coverage'][n][g]['old_single'][b][t]+x['coverage'][n][g]['candidate_single'][b][t] for x in dual)
review={'status':'geometry service-screen alternatives only; not historical city labels or adopted locations','refined_candidate_counts':counts,'focus10_geometry':[{**x,'geometry_improvement_W121':True} for x in rows if x['geometry_improvement_W121']],'old_K5_isolated_50_ids':old_isolated,'no_alternative_focus_ids':negative,'untested_alternative_hubs':344,'no_population_changes':True,'matched_aggregate_recomputed':True,'union_no_duplicates_checked':True,'history_all_unknown':True,'dual_sensitivity':{}}
for n in ['K5','Hstrict']:
 review['dual_sensitivity'][n]={}
 for p in ['2','5','10']:
  review['dual_sensitivity'][n][p]={'both_grade_limits':sum(all(x['dual_service_classification'][n]['sensitivity_pct_2_5_10'][p]) for x in dual),'either_grade_limit':sum(any(x['dual_service_classification'][n]['sensitivity_pct_2_5_10'][p]) for x in dual)}
pathlib.Path('urban-center-decision-review.json').write_text(json.dumps(review,indent=2));pathlib.Path('urban-center-decision-ledger.json').write_text(json.dumps(rows,indent=2))
with open('urban-center-decision-ledger.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['hub_id','W121_geometry_improvement','candidate_service_screen','local_reference_urban_union40','K5_dual_gain_grade6','K5_dual_gain_grade12','Hstrict_dual_gain_grade6','Hstrict_dual_gain_grade12','Hstrict_candidate_minus_old_grade6','Hstrict_candidate_minus_old_grade12','historic_type','adopted'])
 for x in rows:w.writerow([x['hub_id'],x['geometry_improvement_W121'],x['status'],x['local_reference_urban_union40'],*x['dual_increment_best_single_20km_6_12']['K5'],*x['dual_increment_best_single_20km_6_12']['Hstrict'],*x['candidate_minus_old_20km_6_12']['Hstrict'],x['historic_type'],False])
# Main actual quantitative comparisons.
fig,ax=plt.subplots(1,2,figsize=(12,5))
labels=['Old single','Candidate single','Dual union'];modes=['old_single','candidate_single','dual'];x=np.arange(3);width=.18
for a,n in zip(ax,['K5','Hstrict']):
 for j,(g,b) in enumerate([('6','10'),('6','20'),('6','40'),('12','20')]):
  a.bar(x+(j-1.5)*width,[s['focus50_matched_aggregate'][n][g][b][m]['urban']/1e6 for m in modes],width,label=f'{b}km / {g}%')
 a.set_xticks(x,labels);a.set_ylabel('Urban residents reachable (million)');a.set_title(n+' | same 50 catchments');a.grid(axis='y',alpha=.2);a.legend(fontsize=8)
fig.suptitle('WORLD122 | Single vs dual service-center coverage (geometry proxy)');fig.tight_layout();fig.savefig('LIVS-WORLD122-service-coverage.png',dpi=145);plt.close(fig)
# Focus ten actual terrain-gate improved cases; use same Hstrict and 20km, grade6/12.
ten=[x for x in dual if x['hub_id'] in imp];fig,ax=plt.subplots(1,2,figsize=(15,6),sharey=True)
for a,g in zip(ax,['6','12']):
 y=np.arange(len(ten));v=np.array([[x['coverage']['Hstrict'][g][m]['20']['urban'] for m in modes] for x in ten])/1000
 for j,m in enumerate(labels):a.barh(y+(j-1)*.24,v[:,j],.24,label=m)
 a.set_yticks(y,[x['hub_id'] for x in ten]);a.invert_yaxis();a.set_xlabel('Urban residents (thousand)');a.set_title(f'Hstrict | 20km / {g}%');a.grid(axis='x',alpha=.2);a.legend(fontsize=8)
fig.suptitle('WORLD122 | Ten W121 terrain-gate improvement cases');fig.tight_layout();fig.savefig('LIVS-WORLD122-ten-cases.png',dpi=145);plt.close(fig)
print(json.dumps({k:v for k,v in review.items() if k not in ['focus10_geometry','old_K5_isolated_50_ids']},indent=2))
