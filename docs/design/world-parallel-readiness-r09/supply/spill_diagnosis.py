from pathlib import Path
import csv,json,math,os
import numpy as np,networkx as nx
D=Path(__file__).resolve().parent;R=D.parents[1];P=R/'parallel-r03';Q=R/'parallel-r04';R2=R/'parallel-r02';P6=R/'parallel-r06';P7=R/'parallel-r07/supply'
if os.environ.get('R09_OUTPUT'):D=Path(os.environ['R09_OUTPUT']);D.mkdir(exist_ok=True,parents=True)
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
# Preserve existing topology; calculate necessary static elevation head only, never silently fill DEM.
src=(P7/'run.py').read_text();exec(src[src.index("g=np.load(P/'supply/sources/"):src.index("F=c['fields']")])
# nx here is stored downstream raster, networkx imported separately
import networkx as graphlib
z=g['z'].ravel().astype(int);lake=g['lake'].ravel()
out=[];counts=[]
for name,ss in groups.items():
 ids=sorted(ss);graph=graphlib.DiGraph();graph.add_nodes_from(ids);graph.add_edges_from((i,int(nx[i])) for i in ids if int(nx[i]) in ss)
 assert graphlib.is_directed_acyclic_graph(graph)
 usable={}
 for i in reversed(list(graphlib.topological_sort(graph))):
  j=int(nx[i]);usable[i]=max(int(z[i]),usable[j]) if j in usable else int(z[i])
 rows=[]
 for i in ids:
  j=int(nx[i])
  if j not in ss or z[i]>z[j]:continue
  rise=int(z[j]-z[i]);barrier=int(usable[i]-z[i]);assert barrier>=rise
  rr=dict(group=name,cell_id=i,downstream_id=j,local_rise_m=rise,necessary_static_surface_head_to_highest_downstream_m=barrier,local_lake_id=int(lake[i]),downstream_lake_id=int(lake[j]),same_nonzero_lake=bool(lake[i]>0 and lake[i]==lake[j]),head_loss_included=False,alternative_paths_evaluated=False,actual_qualified=False)
  rows.append(rr);out.append(rr)
 counts.append(dict(group=name,blocked_nodes=len(rows),max_local_rise_m=max([x['local_rise_m'] for x in rows],default=0),max_static_downstream_head_m=max([x['necessary_static_surface_head_to_highest_downstream_m'] for x in rows],default=0),same_nonzero_lake=sum(x['same_nonzero_lake'] for x in rows),actual_qualified=False))
with (D/'spill-head-diagnostic.tsv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=out[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(out)
(D/'SPILL-HEAD-SUMMARY.json').write_text(json.dumps(dict(method='Downstream maximum raw DEM elevation on fixed graph, necessary static head only, no dam/depression correction, no storage estimate',groups=counts,actual_qualified=False),indent=2)+'\n')
