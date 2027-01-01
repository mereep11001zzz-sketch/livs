from pathlib import Path
import numpy as np, networkx as nxlib, scipy, scipy.sparse as sp, scipy.sparse.linalg as spl
import csv,json,math
D=Path(__file__).resolve().parent;R=D.parents[1];P=R/'parallel-r03';Q=R/'parallel-r04';R2=R/'parallel-r02';P6=R/'parallel-r06';P7=R/'parallel-r07/supply'
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
# Only original catchment enumeration is reused; networkx and independent sparse solver route within membership.
src=(P7/'run.py').read_text();exec(src[src.index("g=np.load(P/'supply/sources/"):src.index("F=c['fields']")])
# R07 uses nx for downstream array, not networkx.
oldcells=groups
area=4*math.pi*1250**2/N
r=T(D/'cell-runoff.tsv')
summary=[];rows=[];checks=[];negative=[];monthly=T(D/'monthly.tsv')
for name,ss in oldcells.items():
 ids=np.array(sorted(ss)); lookup={int(k):i for i,k in enumerate(ids)}
 ds=np.array([lookup.get(int(nx[k]),-1) for k in ids])
 edges=[(i,int(j)) for i,j in enumerate(ds) if j>=0]
 graph=nxlib.DiGraph(); graph.add_nodes_from(range(len(ids)));graph.add_edges_from(edges)
 if not nxlib.is_directed_acyclic_graph(graph):raise AssertionError(('cycle',name))
 order=list(nxlib.topological_sort(graph));out=ds<0
 i,j=np.array(edges).T if edges else (np.array([],int),np.array([],int))
 M=sp.eye(len(ids),format='csc')-sp.csc_matrix((np.ones(len(i)),(j,i)),shape=(len(ids),len(ids)))
 solve=spl.factorized(M)
 coarse=(ids//W//10)*300+(ids%W//10); yearcases=sorted({x['case'] for x in r});nterm=int(out.sum())
 for case in yearcases:
  for month in range(1,13):
   flux={int(x['coarse_id']):float(x['runoff_mm']) for x in r if x['case']==case and x['group']==name and int(x['month'])==month}
   local=np.array([flux[int(c)]*area*1000 for c in coarse]);assert (local>=0).all()
   v=local.copy()
   for a in order:
    b=ds[a]
    if b>=0:v[b]+=v[a]
   v2=solve(local)
   scale=max(1,float(local.sum()))
   res=abs(float(v[out].sum()-local.sum()))/scale
   compare=float(np.max(abs(v-v2)))/scale
   expected=next(float(t['runoff_m3']) for t in monthly if t['case']==case and t['group']==name and int(t['month'])==month and int(t['year'])==int(next(x['year'] for x in r if x['case']==case)))
   bridge=abs(expected-local.sum())/scale
   if res>1e-12 or compare>1e-12 or bridge>1e-12:raise AssertionError((name,case,month,res,compare,bridge))
   if local.sum()>0:
    lost=float(v[out].max());missing=abs(float(v[out].sum()-lost-local.sum()))/scale
    assert missing>1e-12
    negative.append(dict(group=name,case=case,month=month,dropped_terminal_m3=lost,relative_residual=missing))
   rows.append(dict(group=name,case=case,month=month,fine_cells=len(ids),internal_edges=len(edges),boundary_outlets=nterm,local_runoff_m3=float(local.sum()),boundary_outflow_m3=float(v[out].sum()),mass_rel_residual=res,networkx_vs_sparse_rel_diff=compare,monthly_bridge_rel_diff=bridge,actual_eligible_m3=0))
 summary.append(dict(group=name,fine_cells=len(ids),internal_edges=len(edges),boundary_outlets=nterm,actual_source=False))
for ia,a in enumerate(oldcells):
 for b in list(oldcells)[ia+1:]:checks.append(dict(a=a,b=b,overlap_cells=len(oldcells[a]&oldcells[b]),summation_eligible=False))
# Independent negative control: synthetic cycle rejected, removing a boundary outlet loses mass.
cycle=nxlib.DiGraph([(0,1),(1,0)]);assert not nxlib.is_directed_acyclic_graph(cycle)
# Independently execute acquired synthetic 4-cell example using the acquired graph package.
g4=nxlib.DiGraph([(0,2),(1,2),(2,3)]);test=np.ones(4)
for a in nxlib.topological_sort(g4):
 for b in g4.successors(a):test[b]+=test[a]
assert test[3]==4.0 and len(negative)>0
dump('ROUTING-NEGATIVE-CHECKS.json',negative)
def write(n,rr):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rr[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rr)
write('route-monthly.tsv',rows)
dump('ROUTING-CHECKS.json',dict(networkx=nxlib.__version__,scipy=scipy.__version__,method='topological accumulation vs sparse linear conservation A=I-downstream, instantaneous diagnostic; boundary outlets do not certify intake or route capacity',groups=summary,pairwise_overlap=checks,rows=len(rows),maximum_mass_rel=max(x['mass_rel_residual'] for x in rows),maximum_solver_rel=max(x['networkx_vs_sparse_rel_diff'] for x in rows),cycle_rejected=True,missing_discharge_negative_rows=len(negative),missing_discharge_rejected=True,acquired_synthetic_4cell_reproduced=True,maximum_monthly_bridge_rel=max(x['monthly_bridge_rel_diff'] for x in rows),actual_eligible_m3=0))
