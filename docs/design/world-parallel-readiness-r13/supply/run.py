from pathlib import Path
import csv,json,math,subprocess,os,time
import numpy as np
from scipy.integrate import solve_ivp
D=Path(__file__).resolve().parent;R=D.parents[1];P12=R/'parallel-r12/supply'
if os.environ.get('R13_OUTPUT'):D=Path(os.environ['R13_OUTPUT']);D.mkdir(exist_ok=True,parents=True)
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def J(p):return json.loads(p.read_text())
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def write(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
build=D/'native';subprocess.run(['g++','-O3','-std=c++17',str(Path(__file__).resolve().parent/'cached_route.cpp'),'-o',str(build)],check=True)
def fixture(name,z,A,fill,curves,edges,seeds=None,width=1e-6,initial=1,expect_fail=False):
 seeds=seeds or [0]*len(z);inp=D/(name+'-input.tsv');op=D/(name+'-monthly.tsv');cp=D/(name+'-cells.tsv')
 with inp.open('w') as f:
  f.write(f'{len(z)} {len(edges)} {width:.17g}\n')
  for i in range(len(z)):f.write(' '.join(str(v) for v in [z[i],A[i],seeds[i],fill[i],i,len(curves[i]),*[v for pair in curves[i] for v in pair],*[0]*12])+'\n')
  for e in edges:f.write(' '.join(str(v) for v in e)+'\n')
 p=subprocess.run([str(build),str(inp),str(op),str(cp),'1',str(initial),'1'],capture_output=True)
 if expect_fail:return dict(name=name,exit_code=p.returncode,passed=p.returncode!=0)
 assert p.returncode==0,(name,p.returncode,p.stderr)
 return T(op),T(cp)
coef=math.sqrt(2*9.81)*(2/3)**1.5
ctrl=[]
def height(V,curve,A):
 hs,vs=zip(*curve)
 return hs[-1]+(V-vs[-1])/A if V>=vs[-1] else np.interp(V,vs,hs)
# Independent adaptive ODE on two cells with storage breakpoints and crest thresholds.
for label,z,A,fill,curves,crest in [('flat_pair',[0,0],[2,3],[1,0],[[(0,0)],[(0,0)]],0),('multistage_pair',[1,0],[2,3],[2,0],[[(0,0),(1,.25),(2,1),(3,3)],[(0,0),(.5,.25),(1,.8),(2,3)]],1),('reverse_multistage',[0,1],[3,2],[0,2],[[(0,0),(.5,.25),(1,.8),(2,3)],[(0,0),(1,.25),(2,1),(3,3)]],1),('closed_below_crest',[0,1],[1,1],[.1,0],[[(0,0)],[(1,0)]],2)]:
 width=1e-6;rr,cc=fixture(label,z,A,fill,curves,[(0,1,crest,width,0,0)],width=width)
 init=np.array(A)*np.array(fill)
 def rhs(t,v):
  h=[height(v[i],curves[i],A[i]) for i in range(2)];a=int(h[1]>h[0]);b=1-a;q=coef*width*max(0.,h[a]-max(h[b],crest))**1.5
  return np.array([-q,q]) if a==0 else np.array([q,-q])
 ref=solve_ivp(rhs,(0,31*86400),init,atol=1e-11,rtol=1e-11,max_step=3600).y[:,-1]
 got=np.array([float(x['volume_m3']) for x in cc if x['month']=='1'])
 err=float(abs(ref-got).max());mass=abs(float(got.sum()-init.sum()))
 ctrl.append(dict(name=label,reference=ref.tolist(),observed=got.tolist(),error_m3=err,mass_residual_m3=mass,passed=err<1e-7 and mass<1e-10))
ctrl.append(fixture('negative_curve',[0],[1],[0],[[(0,0),(1,-1)]],[],expect_fail=True))
ctrl.append(fixture('invalid_face_crest',[0,1],[1,1],[0,0],[[(0,0)],[(1,0)]],[(0,1,-1,1,0,0)],expect_fail=True))
assert all(x['passed'] for x in ctrl),ctrl
dump('HYDRAULIC-CONTROLS.json',ctrl)

rows=[];times=[]
for g in [x['group'] for x in J(D/'GEOMETRY-REFINE.json')]:
 print(g,flush=True)
 cases=[(4,'mid',4,8,0),(4,'mid',16,4,0),(4,'mid',16,8,0),(8,'mid',16,8,0),(4,'profile',16,4,0)]+([(4,'mid',16,4,1)] if g=='N03-LOCAL-UNION' else [])
 if os.environ.get('R13_REPLAY_SUBSET') and g=='N03-LOCAL-UNION':cases=cases[:3]
 for conn,mode,res,ns,initial in cases:
  ip=P12/f'{g}-D4-mid.tsv' if res==4 else D/f'{g}-D{conn}-{mode}-curve16.tsv'
  op=D/f'{g}-D{conn}-{mode}-curve{res}-ns{ns}-init{initial}-monthly.tsv'
  cp=D/f'{g}-D{conn}-{mode}-curve{res}-ns{ns}-init{initial}-cells.tsv' if res==16 and mode=='mid' and ns==8 and initial==0 else '-'
  t=time.perf_counter();p=subprocess.run([str(build),str(ip),str(op),str(cp),str(ns),str(initial),'2'],capture_output=True);times.append(dict(group=g,connectivity=conn,geometry=mode,resolution=res,dt_h=24/ns,initial=initial,cache=True,elapsed_s=time.perf_counter()-t))
  assert p.returncode==0,(g,conn,mode,res,ns,initial,p.returncode,p.stderr)
  for x in T(op):rows.append(dict(group=g,connectivity=f'D{conn}',geometry=mode,resolution=res,dt_h=24/ns,initial='R10_stock_candidate' if initial else 'empty',**x,actual_eligible_m3=0))
  write('route-monthly.tsv',rows);dump('TIMING.json',times)
if os.environ.get('R13_REPLAY_SUBSET'):
 build.unlink();raise SystemExit(0)
# Actual matched cache-off benchmark on the same N03 16-section/6h/cold source.
g='N03-LOCAL-UNION';ip=D/f'{g}-D4-mid-curve16.tsv';op=D/'cache-off-N03-6h-monthly.tsv';env=dict(os.environ);env['R13_DISABLE_CACHE']='1'
t=time.perf_counter();p=subprocess.run([str(build),str(ip),str(op),'-','4','0','2'],capture_output=True,env=env);elapsed=time.perf_counter()-t
assert p.returncode==0,p.stderr
match=op.read_bytes()==(D/f'{g}-D4-mid-curve16-ns4-init0-monthly.tsv').read_bytes();assert match
base=next(x['elapsed_s'] for x in times if x['group']==g and x['connectivity']==4 and x['geometry']=='mid' and x['resolution']==16 and x['dt_h']==6 and x['initial']==0)
dump('CACHE-BENCHMARK.json',dict(group=g,matched_output_exact=match,cached_elapsed_s=base,binary_elapsed_s=elapsed,binary_over_cached=elapsed/base,performance_qualified=False,actual_supply=False))
build.unlink()
