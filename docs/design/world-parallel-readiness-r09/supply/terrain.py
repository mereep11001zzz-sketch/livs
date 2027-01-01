from pathlib import Path
import csv,json,math,hashlib,os,subprocess
import numpy as np,networkx as nxlib,scipy,scipy.sparse as sp,scipy.sparse.linalg as spl
D=Path(__file__).resolve().parent;R=D.parents[1];P=R/'parallel-r03';Q=R/'parallel-r04';R2=R/'parallel-r02';P6=R/'parallel-r06';P7=R/'parallel-r07/supply';P8=R/'parallel-r08/supply'
if os.environ.get('R09_OUTPUT'):D=Path(os.environ['R09_OUTPUT']);D.mkdir(exist_ok=True,parents=True)
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def write(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
src=(P7/'run.py').read_text();exec(src[src.index("g=np.load(P/'supply/sources/"):src.index("F=c['fields']")])
z=g['z'].ravel().astype(float);lake=g['lake'].ravel();area=4*math.pi*1250**2/N; fine=groups
p8=T(P8/'cell-runoff.tsv')
p9=T(D/'cell-runoff.tsv')
cases={'R08-coupled': [r for r in p8 if r['case']=='coupled-3h'],'R09-symmetric':p9}
# Candidate-only roughness and hydraulic radius; not measured or tuned.
roughness=.04; hydraulic_radius=.5
edges=[];summary=[];route=[];instant=[];controls=[]
build=D/'route-native';subprocess.run(['g++','-O3','-std=c++17',str(Path(__file__).resolve().parent/'route.cpp'),'-o',str(build)],check=True)
def dist(i,j):
 # Equal-area tile centers (global lat via asin) and wrapped longitude.
 phi=np.arcsin(np.clip(1-2*(np.array([i//W,j//W])+.5)/1500,-1,1))
 dl=2*np.pi*((j%W-i%W)/W)
 h=np.sin((phi[1]-phi[0])/2)**2+np.cos(phi[0])*np.cos(phi[1])*np.sin(dl/2)**2
 return float(2*1250000*np.arcsin(np.sqrt(np.clip(h,0,1))))
# Independent native analytic control: one reach, uniform 1-day forcing, constant tau=1 day.
test=D/'route-control.tsv';test.write_text('2\n1 0 86400 '+ ' '.join(str(31.) if m==0 else '0' for m in range(12))+'\n-1 1 0 '+ ' '.join('0' for m in range(12))+'\n')
subprocess.run([str(build),str(test),str(D/'route-control-result.tsv'),'1'],check=True)
r0=T(D/'route-control-result.tsv')[0]
expected=1-np.exp(-31); observed=float(r0['storage_end_m3'])
controls.append(dict(name='single reach constant inflow analytic',expected_storage_m3=float(expected),computed_storage_m3=observed,error=abs(observed-expected),passed=bool(abs(observed-expected)<1e-12)))
assert controls[-1]['passed']
# One blocked cell and candidate boundary, independent direct routing.
test2=D/'blocked-control.tsv';test2.write_text('2\n-1 1 0 '+' '.join('1' for _ in range(12))+'\n-1 2 0 '+' '.join('2' for _ in range(12))+'\n')
subprocess.run([str(build),str(test2),str(D/'blocked-control-result.tsv'),'1'],check=True)
r0=T(D/'blocked-control-result.tsv')[0];controls.append(dict(name='blocked ledger separate from boundary',expected_boundary=1,expected_blocked=2,boundary=float(r0['boundary_m3']),blocked=float(r0['blocked_m3']),passed=bool(abs(float(r0['blocked_m3'])-2)<1e-12 and abs(float(r0['boundary_m3'])-1)<1e-12)))
assert controls[-1]['passed']
# Two serial equal linear reservoirs under a constant unit/day step input, independent closed form.
# Unlike the short actual candidate travel times and monthly forcing, this manufactured test reveals integration order.
test3=D/'cascade-control.tsv';test3.write_text('3\n1 0 864000 '+ ' '.join(str(31.) if m==0 else '0' for m in range(12))+'\n2 0 864000 '+ ' '.join('0' for m in range(12))+'\n-1 1 0 '+ ' '.join('0' for m in range(12))+'\n')
expected=10*(2-(2+31/10)*np.exp(-31/10));errors=[]
for ns in (1,2,4,8):
 result=D/f'cascade-control-{ns}.tsv';subprocess.run([str(build),str(test3),str(result),str(ns)],check=True)
 observed=float(T(result)[0]['storage_end_m3']);errors.append(dict(dt_h=24/ns,observed_storage_m3=observed,absolute_error_m3=abs(observed-expected)))
controls.append(dict(name='two serial reservoirs analytical transient',expected_storage_m3=float(expected),refinements=errors,passed=bool(all(errors[i+1]['absolute_error_m3']<errors[i]['absolute_error_m3'] for i in range(3)) and errors[-1]['absolute_error_m3']<1e-3)))
assert controls[-1]['passed']
for name,ss in fine.items():
 ids=np.array(sorted(ss));look={int(k):i for i,k in enumerate(ids)};down=np.array([look.get(int(nx[k]),-1) for k in ids]);kind=np.ones(len(ids),int);tau=np.zeros(len(ids));graph=nxlib.DiGraph();graph.add_nodes_from(range(len(ids)))
 for i,k in enumerate(ids):
  j=down[i]
  if j<0:continue
  p=ids[j];length=dist(k,p);drop=z[k]-z[p]
  dr=abs(k//W-p//W);dc=min(abs(k%W-p%W),W-abs(k%W-p%W));adj=(dr<=1 and dc<=1 and dr+dc>0)
  slope=drop/length if length>0 else 0.
  if not adj:why='nonlocal_edge'
  elif drop<0:why='uphill_unresolved'
  elif drop==0:why='flat_unresolved'
  else:why='positive_grade_candidate'
  if why=='positive_grade_candidate':
   # Scenario reach travel/linear storage based on hydraulic-radius/roughness, no channel dimensions verified.
   velocity=hydraulic_radius**(2/3)*math.sqrt(slope)/roughness; tau[i]=length/velocity;kind[i]=0;graph.add_edge(i,int(j))
  else:kind[i]=2
  edges.append(dict(group=name,cell_id=int(k),downstream_id=int(p),elevation_m=float(z[k]),downstream_elevation_m=float(z[p]),drop_m=float(drop),length_m=length,slope=float(slope),lake_id=int(lake[k]),downstream_lake_id=int(lake[p]),candidate_tau_s=float(tau[i]),classification=why,actual_qualified=False))
 assert nxlib.is_directed_acyclic_graph(graph)
 order=list(nxlib.topological_sort(graph));pos={x:i for i,x in enumerate(order)}
 out=kind==1;block=kind==2;internal=kind==0
 ed=[x for x in edges if x['group']==name]
 summary.append(dict(group=name,fine_cells=len(ids),internal_positive=int(internal.sum()),uphill=sum(e['classification']=='uphill_unresolved' for e in ed),flat=sum(e['classification']=='flat_unresolved' for e in ed),nonlocal_edges=sum(e['classification']=='nonlocal_edge' for e in ed),blocked_nodes=int(block.sum()),boundary_nodes=int(out.sum()),max_tau_s=float(tau.max()),candidate_hydraulic_radius_m=hydraulic_radius,candidate_roughness=roughness,actual_qualified=False))
 il,jl=np.array(list(graph.edges())).T if graph.number_of_edges() else (np.array([],int),np.array([],int))
 A=sp.eye(len(ids),format='csc')-sp.csc_matrix((np.ones(len(il)),(jl,il)),shape=(len(ids),len(ids)));solve=spl.factorized(A)
 coarse=(ids//W//10)*300+(ids%W//10)
 for cname,rr in cases.items():
  srcvol=np.zeros((len(ids),12))
  for m in range(1,13):
   vals={int(r['coarse_id']):float(r['runoff_mm']) for r in rr if r['group']==name and int(r['month'])==m};srcvol[:,m-1]=np.array([vals[int(x)]*area*1000 for x in coarse])
   a0=srcvol[:,m-1];acc=a0.copy()
   for i in order:
    if kind[i]==0:acc[down[i]]+=acc[i]
   b=solve(a0);scale=max(1,float(a0.sum()))
   res=abs(float(acc[out].sum()+acc[block].sum()-a0.sum()))/scale;diff=float(abs(acc-b).max())/scale
   assert res<1e-12 and diff<1e-12
   instant.append(dict(group=name,case=cname,month=m,input_m3=float(a0.sum()),boundary_m3=float(acc[out].sum()),blocked_m3=float(acc[block].sum()),relative_residual=res,independent_solver_relative_diff=diff,actual_eligible_m3=0))
  # Run exact same fine grid and volume across time-step refinements.
  # A repeated seasonal input is a routing stress fixture only, not proof of source periodicity.
  infile=D/f'{name}-{cname}-route-input.tsv'
  with infile.open('w') as f:
   f.write(str(len(ids))+'\n')
   for i in order:f.write(f'{pos[down[i]] if kind[i]==0 else -1} {kind[i]} {tau[i]:.17g} '+' '.join(f'{v:.17g}' for v in srcvol[i])+'\n')
  for ns in (1,2,4,8):
   outfile=D/f'{name}-{cname}-{ns}-route.tsv';subprocess.run([str(build),str(infile),str(outfile),str(ns)],check=True)
   for r0 in T(outfile):route.append(dict(group=name,case=cname,dt_h=24/ns,**r0,actual_eligible_m3=0))
write('terrain-edges.tsv',edges);write('route-monthly.tsv',route);write('instantaneous-checks.tsv',instant)
dump('TERRAIN-AUDIT.json',summary);dump('ROUTE-CONTROLS.json',controls)
# Compiled artifact is not a redistributable source asset and may contain build-specific bytes.
build.unlink()
