import csv,json,statistics,sys
from pathlib import Path
P=Path(sys.argv[1] if len(sys.argv)>1 else '.')
rows=list(csv.DictReader((P/'active-set.csv').open()));assert len(rows)==36 and all(x['full_state_exact']=='1' for x in rows)
m={}
for r in rows:
 k=(int(r['population']),float(r['activity_fraction']));m.setdefault(k,[]).append(r)
summary=[];det=[]
for (n,f),a in sorted(m.items()):
 assert len(a)==3 and len({q['checksum']for q in a})==1
 t=[float(q['full_scan_ms'])for q in a];u=[float(q['active_index_ms'])for q in a]
 v=dict(population=n,activity_fraction=f,ticks=30,trials=3,full_scan_ms_median=statistics.median(t),active_index_ms_median=statistics.median(u),full_scan_ms_range=[min(t),max(t)],active_index_ms_range=[min(u),max(u)],median_speed_ratio=statistics.median(t)/statistics.median(u),all_states_exact=True,checksum=a[0]['checksum'])
 summary.append(v);det.append({k:v[k] for k in ('population','activity_fraction','ticks','trials','all_states_exact','checksum')})
(P/'BENCHMARK-SUMMARY.json').write_text(json.dumps(dict(scope='single-thread synthetic known rotating active index; input schedule free, no event discovery, collision, AI, graphics, durability or inter-agent interaction; wall time varies under concurrent work',trials=36,all_states_exact=True,summary=summary),indent=2)+'\n')
(P/'DETERMINISTIC-CHECK.json').write_text(json.dumps(det,indent=2)+'\n')
for q in summary: print(q['population'],q['activity_fraction'],round(q['full_scan_ms_median'],3),round(q['active_index_ms_median'],3),round(q['median_speed_ratio'],2))
