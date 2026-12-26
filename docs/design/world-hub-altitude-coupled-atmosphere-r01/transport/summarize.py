import pathlib, json, sys, numpy as np
p=pathlib.Path(sys.argv[1]);variants=['K5','H1','H2','Hmix','Hstrict'];data={k:json.load(open(p/k/'hub-audit.json')) for k in variants};base={r['hub_id']:r for r in data['K5']['hubs']};out={}
for k,a in data.items():
 x={r['hub_id']:r for r in a['hubs']};assert set(x)==set(base) and all(x[h]['cell_id']==base[h]['cell_id'] for h in x)
 changed=[h for h in x if x[h]['height_m']!=base[h]['height_m']]
 good=[h for h in base if base[h]['screening_class']=='same_owner_6pct_exit']
 out[k]={'summary':a['summary'],'changed_altitude_hubs':[{'hub_id':h,'cell_id':x[h]['cell_id'],'old_height_m':base[h]['height_m'],'candidate_height_m':x[h]['height_m'],'old_screen':base[h]['screening_class'],'candidate_screen':x[h]['screening_class'],'old_7x7_center_minus_local_median_m':base[h]['land_local_7x7']['center_minus_neighbor_median_m'],'new_7x7_center_minus_local_median_m':x[h]['land_local_7x7']['center_minus_neighbor_median_m'],'old_7x7_p95_grade_pct':base[h]['land_local_7x7']['internal_land_edge_p95_grade_pct'],'new_7x7_p95_grade_pct':x[h]['land_local_7x7']['internal_land_edge_p95_grade_pct']} for h in changed],'changed_while_K5_good6pct':[h for h in changed if h in good],'K5_good6pct_exit_lost':[h for h in good if x[h]['screening_class']!='same_owner_6pct_exit'],'remaining_same_owner_all_over12':[h for h in x if x[h]['screening_class']=='same_owner_all_exits_over12pct'],'remaining_pure_geometry_all_over12':a['summary']['all_land_exits_over12'],'media_same':a['summary']['media_violations']==data['K5']['summary']['media_violations']}
assert not out['Hstrict']['changed_while_K5_good6pct'] and not out['Hstrict']['K5_good6pct_exit_lost']
q={'status':'candidate only','variants':out}
(p/'comparison-summary.json').write_text(json.dumps(q,ensure_ascii=False,indent=2))
print([(k,len(a['changed_altitude_hubs']),a['remaining_pure_geometry_all_over12'],a['remaining_same_owner_all_over12']) for k,a in out.items()])
