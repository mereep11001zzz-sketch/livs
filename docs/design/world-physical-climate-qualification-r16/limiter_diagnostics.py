"""R16 actual ledger diagnostic, not an attribution to one cap:
L[12] = raw minus pair limiting and thermal limiting together."""
import json
r=json.load(open('all-column-results.json'))
out=[]
for x in r:
 if x['case'] not in ('mixed_seeded','dry_snow') or x['B']!=48 or (x['case']=='dry_snow' and x['shape']=='gamma'):continue
 L=x['ledger'];out.append(dict(key=x['key'],case=x['case'],K=x['cohorts'],temporal=x['temporal_mode'],dt=x['dtcap'],collision=x['collision_mode'],ground=x['ground_total'],accepted_events=L[3],suppressed_events=L[12],suppressed_fraction=L[12]/max(L[3]+L[12],1e-30),rime_mass=L[4],net_vapor=L[7],evaporated_number=sum(d[2] for d in x['vapor_diagnostics']),activation=L[0],note='combined pair and thermal limiter; no single-mechanism attribution'))
json.dump(out,open('limiter-diagnostics.json','w'),indent=2)
