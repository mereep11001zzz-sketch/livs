from pathlib import Path
import csv,json,math,subprocess,os
import numpy as np,networkx as nx,scipy.sparse as sp,scipy.sparse.linalg as spl
D=Path(__file__).resolve().parent;R=D.parents[1]
if os.environ.get('R10_OUTPUT'):D=Path(os.environ['R10_OUTPUT']);D.mkdir(exist_ok=True,parents=True)
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def J(p):return json.loads(p.read_text())
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def write(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
data=J(D/'FLOOD-GEOMETRY.json');build=D/'spill-native'
subprocess.run(['g++','-O3','-std=c++17',str(Path(__file__).resolve().parent/'spill_route.cpp'),'-o',str(build)],check=True)
controls=[]
# Below-cap input should never flow, no initial reservoir water.
# Independent mass/elevation/raster control: capacity 10 m3, 2m2, stage from 0 to 5m.
def native_fixture(n,lines,ns=1,full=0):
 ip=D/(n+'-input.tsv');op=D/(n+'-result.tsv');ip.write_text(str(len(lines))+'\n'+'\n'.join(lines)+'\n')
 subprocess.run([str(build),str(ip),str(op),str(ns),str(full)],check=True);return T(op)
def line(kind,down,sill,cap,area,tau,gap,k,pts,m):
 return ' '.join(str(x) for x in [kind,down,sill,cap,area,tau,gap,k,len(pts)]+[v for p in pts for v in p]+list(m))
rr=native_fixture('below-sill',[line(1,-1,5,10,2,0,-1,1,[(0,0,2),(5,10,2)],[3]+[0]*11)])
x=rr[0];controls.append(dict(name='below spill capacity',expected_boundary_m3=0,expected_storage_m3=3,observed_boundary_m3=float(x['boundary_m3']),observed_storage_m3=float(x['storage_end_m3']),passed=abs(float(x['boundary_m3']))<1e-12 and abs(float(x['storage_end_m3'])-3)<1e-12))
# Filled basin with one day uniform inflow; test an independent scalar root via scipy brentq, monthly output.
from scipy.optimize import brentq
rr=native_fixture('overflow-root',[line(1,-1,5,10,2,0,-1,1,[(0,0,2),(5,10,2)],[31]+[0]*11)],full=1)
v=10.;qtot=0
for k in range(31):
 v0=v+1.;v=brentq(lambda x:x+86400*max(0.,(x-10)/2)**1.5-v0,10,v0,xtol=1e-12);qtot+=v0-v
x=rr[0];controls.append(dict(name='overflow independent Brent root',expected_boundary_m3=qtot,observed_boundary_m3=float(x['boundary_m3']),expected_storage_m3=v,observed_storage_m3=float(x['storage_end_m3']),passed=abs(float(x['boundary_m3'])-qtot)<1e-8 and abs(float(x['storage_end_m3'])-v)<1e-8))
# Downstream filled high-level stage blocks upstream outflow; preserved as pond storage.
# Test direct backwater in native code: downstream initial full cap at sill=7 > upstream sill=5.
rr=native_fixture('backwater-shutoff',[line(1,1,5,10,2,0,-1,1,[(0,0,2),(5,10,2)],[1]+[0]*11),line(1,-1,7,14,2,0,-1,1,[(0,0,2),(7,14,2)],[0]*12)],full=1)
x=rr[0];controls.append(dict(name='downstream hydraulic head prevents crest discharge',expected_boundary_m3=0,expected_total_storage_m3=25,observed_boundary_m3=float(x['boundary_m3']),observed_total_storage_m3=float(x['storage_end_m3']),backwater_steps=int(x['backwater_steps']),passed=abs(float(x['boundary_m3']))<1e-12 and abs(float(x['storage_end_m3'])-25)<1e-10 and int(x['backwater_steps'])>0))
ip=D/'bounded-control-input.tsv';op=D/'bounded-control-result.tsv'
ip.write_text('1\n'+line(1,-1,5,10,2,0,.01,1,[(0,0,2),(5,10,2)],[31000]+[0]*11)+'\n')
subprocess.run([str(build),str(ip),str(op),'1','0','1'],check=True)
rr=T(op);x=rr[0];u=float(x['unresolved_expansion_m3']);res=float(x['residual_m3'])
controls.append(dict(name='bounded stage unresolved volume retained',unresolved_m3=u,max_head_m=float(x['max_excess_head_m']),residual_m3=res,passed=u>0 and float(x['max_excess_head_m'])<=.01+1e-10 and abs(res)<1e-8 and int(x['expansion_events'])>0))
assert all(x['passed'] for x in controls)
dump('HYDRAULIC-CONTROLS.json',controls)
rows=[];check=[]
# Candidate Manning reaches plus broad-crested overflow. g=9.81, Cd=1 (ideal), roughness=.04,
# hydraulic radius=.5m, width 10 vs 30m are sensitivity settings only. No hydraulic calibration.
def prepare(name,nodes,width,alt):
 graph=nx.DiGraph();graph.add_nodes_from(x['id'] for x in nodes)
 chosen={}
 for x in nodes:
  e=x['alternate'] if alt else x['primary'];chosen[x['id']]=e
  if e['to']>=0:graph.add_edge(x['id'],e['to'])
 assert nx.is_directed_acyclic_graph(graph)
 order=list(nx.topological_sort(graph));pos={i:j for j,i in enumerate(order)}
 # Independent accounting if every local volume ultimately passed all spill crests; not dynamic output.
 i,j=np.array(list(graph.edges())).T if graph.number_of_edges() else (np.array([],int),np.array([],int))
 n=len(nodes);A=sp.eye(n,format='csc')-sp.csc_matrix((np.ones(len(i)),(j,i)),shape=(n,n));solve=spl.factorized(A)
 m=np.array([x['month_input_m3'] for x in nodes]);seed=np.array([chosen[k]['to']<0 for k in range(n)])
 if width==10:
  for mo in range(12):
   v=m[:,mo].copy()
   for k in order:
    if chosen[k]['to']>=0:v[chosen[k]['to']]+=v[k]
   exact=solve(m[:,mo]);total=float(m[:,mo].sum());res=abs(float(v[seed].sum())-total)/max(1,total);diff=float(abs(v-exact).max())/max(1,total)
   assert max(res,diff)<1e-12
   check.append(dict(group=name,path_policy='alternate' if alt else 'primary',month=mo+1,input_m3=total,open_boundary_if_infinite_head_m3=float(v[seed].sum()),mass_relative_residual=res,independent_relative_difference=diff,actual_eligible_m3=0))
 ip=D/f'{name}-w{width}-alt{int(alt)}-input.tsv'
 with ip.open('w') as f:
  f.write(str(n)+'\n')
  for k in order:
   x=nodes[k];e=chosen[k];down=pos[e['to']] if e['to']>=0 else -1
   kind=1 if x['kind']=='weir' else (0 if down>=0 else 2)
   # geometry actual raster; reach hydraulic properties are scenario-only.
   tau=e['length_m']/(.5**(2/3)*math.sqrt(e['grade'])/.04) if kind==0 else 0
   coef=width*math.sqrt(2*9.81)*(2/3)**1.5 if kind==1 else 0
   gap=x['next_higher_spill_gap_m'] if x['next_higher_spill_gap_m'] is not None else -1
   f.write(line(kind,down,x['spill_m'],x['capacity_m3'],x['area_m2'],tau,gap,coef,x['stage_curve'],x['month_input_m3'])+'\n')
 return ip
for name,nodes in data.items():
 print(name,flush=True)
 for width,alt,initial,steps in [(10,False,0,(1,2,4,8)),(30,False,0,(8,)),(10,False,1,(8,)),(10,True,0,(8,))]:
  ip=prepare(name,nodes,width,alt)
  # Duplicate primary geometry accounting from full initialization is removed below.
  for ns in steps:
   op=D/f'{name}-w{width}-alt{int(alt)}-full{initial}-ns{ns}.tsv'
   subprocess.run([str(build),str(ip),str(op),str(ns),str(initial)],check=True)
   for x in T(op):rows.append(dict(group=name,width_m=width,path_policy='alternate' if alt else 'primary',initial='filled_to_spill' if initial else 'empty',mode='unbounded_diagnostic',dt_h=24/ns,**x,actual_eligible_m3=0))
  # preserve already completed groups to make interruptions inspectable
  write('route-monthly.tsv',rows)
# Bounded stage policy: excess beyond known next higher level is an unresolved mass ledger,
# not routed or assumed lost. Only primary empty width10 3h, matched as a conservative diagnostic.
for name,nodes in data.items():
 ip=D/f'{name}-w10-alt0-input.tsv';op=D/f'{name}-bounded-ns8.tsv'
 subprocess.run([str(build),str(ip),str(op),'8','0','1'],check=True)
 for x in T(op):rows.append(dict(group=name,width_m=10,path_policy='primary',initial='empty',mode='bounded_geometry',dt_h=3,**x,actual_eligible_m3=0))
write('route-monthly.tsv',rows)
check=list({(r['group'],r['path_policy'],r['month']):r for r in check}.values())
write('independent-spill-routing.tsv',check)
build.unlink()
