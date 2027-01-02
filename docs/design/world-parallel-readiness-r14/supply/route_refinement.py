from terrain import *
import subprocess
# matched geometry and route input: only capacity knot refinement changes.
g='N03-LOCAL-UNION';_,p,A,ids=next(x for x in group_inputs() if x[0]==g)
m='edge_hold';c=sampled_curve(p,A,m,16);raw=(D/f'{g}-D4-{m}.tsv').read_text().splitlines();n=len(p)
ip=D/f'{g}-D4-{m}-curve16.tsv'
with ip.open('w') as f:
 f.write(raw[0]+'\n')
 for line,(h,V) in zip(raw[1:n+1],c):
  r=line.split();f.write(' '.join([*r[:5],str(len(h)),*[format(v,'.17g') for pt in zip(h,V) for v in pt],*r[-12:]])+'\n')
 f.write('\n'.join(raw[n+1:])+'\n')
exe=D/'refined-native';subprocess.run(['g++','-O3','-std=c++17',str(Path(__file__).resolve().parent/'cached_route.cpp'),'-o',str(exe)],check=True)
o=D/f'{g}-D4-{m}-curve16-6h.tsv';subprocess.run([str(exe),str(ip),str(o),'-','4','0','2'],check=True);exe.unlink()
a=[x for x in T(D/f'{g}-D4-{m}-6h.tsv') if x['year']=='2'];b=[x for x in T(o) if x['year']=='2'];base=[x for x in T(P/f'{g}-D4-mid-curve16-ns4-init0-monthly.tsv') if x['year']=='2'];assert len(a)==len(b)==len(base)==12
def f(rr):return np.array([float(x['boundary_m3']) for x in rr])
dump('MATCHED-NUMERICAL-ROUTE.json',dict(group=g,mode=m,dt_h=6,section8_boundary_m3=float(f(a).sum()),section16_boundary_m3=float(f(b).sum()),legacy16_boundary_m3=float(f(base).sum()),monthly_L1_numerical_change_m3=float(abs(f(a)-f(b)).sum()),monthly_L1_matched16_geometry_change_m3=float(abs(f(b)-f(base)).sum()),section16_year2_drift_m3=float(b[-1]['storage_end_m3'])-float(b[0]['storage_begin_m3']),section16_max_depth_m=max(float(x['max_depth_m']) for x in b),actual_qualified=False))
