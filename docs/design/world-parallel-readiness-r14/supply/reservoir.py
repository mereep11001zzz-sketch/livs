from terrain import *
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.integrate import solve_ivp
import subprocess
B=D/'reservoir-native';subprocess.run(['g++','-O3','-std=c++17',str(Path(__file__).resolve().parent/'cached_route.cpp'),'-o',str(B)],check=True)
out=[]
def execute(name,lines,initial=0):
 p=D/(name+'.tsv');p.write_text('\n'.join(lines)+'\n');o=D/(name+'-monthly.tsv');c=D/(name+'-cells.tsv')
 r=subprocess.run([str(B),str(p),str(o),str(c),'4',str(initial),'1'],capture_output=True,text=True)
 assert r.returncode==0,r.stderr
 return T(o),T(c)
for g in ('N06-SOUTH-30','N03-LOCAL-UNION'):
 for conn in (4,8):
  for mode in ('center_hold','edge_hold'):
   p=Path(__file__).resolve().parent/f'{g}-D{conn}-{mode}.tsv'
   if not p.exists():continue
   lines=p.read_text().splitlines();n,m,_=lines[0].split();n=int(n);m=int(m)
   if len(lines)!=1+n+m:continue
   nodes=[x.split() for x in lines[1:n+1]];edges=[x.split() for x in lines[n+1:]]
   ij=np.array([(int(x[0]),int(x[1])) for x in edges])
   num,l=connected_components(coo_matrix((np.ones(len(ij)),(ij[:,0],ij[:,1])),shape=(n,n)),directed=False)
   openlabels=set(l[i] for i in range(n) if nodes[i][2]=='1');closed=np.flatnonzero(~np.isin(l,list(openlabels)))
   if not len(closed):out.append(dict(group=g,connectivity=f'D{conn}',mode=mode,closed_cells=0,closed_components=0,monthly_checks=0,positive_volume_checks=0,max_absolute_residual_m3=0,max_relative_residual=0,actual_qualified=False));continue
   mp={int(i):k for k,i in enumerate(closed)};e=[[mp[int(x[0])],mp[int(x[1])],*x[2:]] for x in edges if int(x[0]) in mp]
   assert all(nodes[i][2]=='0' for i in closed)
   rows,c=execute(g+f'-D{conn}-{mode}-closed',[f'{len(closed)} {len(e)} 10',*[' '.join(nodes[i]) for i in closed],*[' '.join(map(str,x)) for x in e]])
   expected=np.cumsum(np.array([[float(t) for t in nodes[i][-12:]] for i in closed]).sum(axis=0));got=np.array([float(x['storage_end_m3']) for x in rows]);err=abs(got-expected)
   assert all(float(x['boundary_m3'])==0 for x in rows) and (err/np.maximum(1,expected)).max()<1e-10
   out.append(dict(group=g,connectivity=f'D{conn}',mode=mode,closed_cells=len(closed),closed_components=len(set(l[closed])),monthly_checks=12,positive_volume_checks=int((expected>0).sum()),max_absolute_residual_m3=float(err.max()),max_relative_residual=float((err/np.maximum(1,expected)).max()),actual_qualified=False))
dump('CLOSED-RESERVOIRS.json',out)
# direct nonlinear inverse analytical vs native piecewise curve, same actual shared profile endpoints abstract fixture.
ref=[]
for mode in ('center_hold','edge_hold'):
 p=np.array([[0,0,2,2,0],[1,2,4,4,2]],float);A=np.ones(2);t,w=geom(p,mode);crest=2.;width=1e-6;init=np.array([3.,0.]);coef=np.sqrt(2*9.81)*(2/3)**1.5
 def rhs(_,V):
  h=invert(np.maximum(0,V),t,w,A);d=int(h[1]>h[0]);r=1-d;q=coef*width*max(0,h[d]-max(crest,h[r]))**1.5;return np.array([-q,q]) if d==0 else np.array([q,-q])
 expected=solve_ivp(rhs,(0,31*86400),init,rtol=1e-10,atol=1e-11,max_step=86400).y[:,-1]
 for ns in (4,8,16):
  curve=sampled_curve(p,A,mode,ns);lines=['2 1 10']
  for i,(h,V) in enumerate(curve):lines.append(' '.join(map(str,[p[i,0],A[i],0,init[i],i,len(h),*[x for pt in zip(h,V) for x in pt],*[0]*12])))
  lines.append(f'0 1 {crest} {width} 0 0')
  rows,c=execute(f'{mode}-reservoir-{ns}',lines,1);got=np.array([float(x['volume_m3']) for x in c if x['month']=='1'])
  ref.append(dict(mode=mode,sections=ns,direct_reference=expected.tolist(),piecewise=got.tolist(),L1_m3=float(abs(got-expected).sum()),mass_residual_m3=float(abs(got.sum()-init.sum())),actual_qualified=False))
dump('RESERVOIR-ODE.json',ref);B.unlink()
