from pathlib import Path
import csv,json,math,subprocess,os
import numpy as np
from scipy.integrate import solve_ivp
D=Path(__file__).resolve().parent;R=D.parents[1]
if os.environ.get('R11_OUTPUT'):D=Path(os.environ['R11_OUTPUT']);D.mkdir(exist_ok=True,parents=True)
def T(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def J(p):return json.loads(p.read_text())
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def write(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
build=D/'wet-native';subprocess.run(['g++','-O3','-std=c++17',str(Path(__file__).resolve().parent/'wet_route.cpp'),'-o',str(build)],check=True)
def fixture(name,z,a,fill,edges,seeds=None,width=1e-6,full=1,inputs=None,expect_fail=False):
 seeds=seeds or [0]*len(z);inputs=inputs or [[0]*12 for x in z];ip=D/(name+'-input.tsv');op=D/(name+'-monthly.tsv');cp=D/(name+'-cells.tsv')
 with ip.open('w') as f:
  f.write(f'{len(z)} {len(edges)} {width:.17g}\n')
  for i in range(len(z)):f.write(' '.join(str(v) for v in [z[i],a[i],seeds[i],fill[i],i,*inputs[i]])+'\n')
  for x in edges:f.write(' '.join(str(v) for v in x)+'\n')
 p=subprocess.run([str(build),str(ip),str(op),str(cp),'1',str(full),'1'],capture_output=True)
 if expect_fail:return dict(name=name,exit_code=p.returncode,passed=p.returncode!=0)
 assert p.returncode==0,(name,p.returncode,p.stderr)
 return T(op),T(cp)
coef=math.sqrt(2*9.81)*(2/3)**1.5
ctrl=[]
# Independent ODE, not implementation of analytic formula. Include crossing crest and reversed direction.
for label,z,a,fill,crest in [('equal_basin',[0,0],[2,3],[1,0],0),('crest_crossing',[2,0],[5,1],[1,0],2),('reverse_head',[0,2],[1,5],[0,1],2),('below_sill',[0,1],[1,1],[.1,.0],2)]:
 width=1e-6;r,c=fixture(label,z,a,fill,[(0,1,crest,width,0,0)],width=width)
 initial=np.array(fill)*np.array(a)
 def rhs(t,v):
  h=np.array(z)+v/np.array(a);hi=int(h[1]>h[0]);lo=1-hi
  q=coef*width*max(0,h[hi]-max(h[lo],crest))**1.5
  return np.array([-q,q]) if hi==0 else np.array([q,-q])
 ref=solve_ivp(rhs,(0,31*86400),initial,rtol=2e-12,atol=2e-12).y[:,-1]
 got=np.array([float(x['volume_m3']) for x in c if int(x['month'])==1])
 err=float(abs(got-ref).max());mass=float(abs(got.sum()-initial.sum()))
 ctrl.append(dict(name=label,independent_ode_volume_m3=ref.tolist(),native_volume_m3=got.tolist(),max_abs_diff_m3=err,mass_abs_diff_m3=mass,passed=err<1e-8 and mass<1e-12))
# Independent open outlet analytic. Closed no outlet remains stored across year.
r,c=fixture('outlet_analytic',[0],[2],[1],[],seeds=[1],width=1e-6)
ref=2/(1+.5*(1/2)*coef*1e-6*31*86400)**2
got=float(c[0]['volume_m3'])
ctrl.append(dict(name='open outlet analytic',reference_m3=ref,native_m3=got,passed=abs(ref-got)<1e-11))
r,c=fixture('closed_input',[0],[2],[0],[],inputs=[[12]+[0]*11],full=0)
ctrl.append(dict(name='closed basin retained, no phantom outlet',storage_m3=float(r[-1]['storage_end_m3']),outflow_m3=sum(float(x['boundary_m3']) for x in r),passed=abs(float(r[-1]['storage_end_m3'])-12)<1e-12 and sum(float(x['boundary_m3']) for x in r)==0))
ctrl.append(fixture('invalid_crest',[0,1],[1,1],[0,0],[(0,1,0,1,0,0)],expect_fail=True))
ctrl.append(fixture('invalid_initial',[0],[1],[-1],[],expect_fail=True))
assert all(x['passed'] for x in ctrl),ctrl
dump('HYDRAULIC-CONTROLS.json',ctrl)
rows=[];aud=J(D/'NETWORK-AUDIT.json')
for group in [x['group'] for x in aud]:
 print(group,flush=True)
 for conn,width,initial,ns in [(4,10,0,1),(4,10,0,2),(4,10,0,4),(4,10,0,8),(4,30,0,8),(8,10,0,8),(4,10,1,8)]:
  ip=D/f'{group}-D{conn}-w{width}.tsv';op=D/f'{group}-D{conn}-w{width}-full{initial}-ns{ns}-monthly.tsv'
  cp=D/f'{group}-D{conn}-w{width}-full{initial}-ns{ns}-cells.tsv' if ns==8 and width==10 and initial==0 else '-'
  p=subprocess.run([str(build),str(ip),str(op),str(cp),str(ns),str(initial),'2'],capture_output=True)
  assert p.returncode==0,(group,conn,width,ns,p.returncode,p.stderr)
  for x in T(op):rows.append(dict(group=group,connectivity=f'D{conn}',width_m=width,initial='filled_R10_hypothesis' if initial else 'empty',dt_h=24/ns,**x,actual_eligible_m3=0))
  write('route-monthly.tsv',rows)
build.unlink()
