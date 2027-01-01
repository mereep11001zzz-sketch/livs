"""Independent ballistic sorting quadrature versus actual finite section/bin
projection and conservative upwind vertical migration; R11 exact same slab
1000m, fixed reference density and no sources."""
import numpy as np,math,json
from scipy.integrate import quad
from scipy.special import roots_laguerre
from sectional import setup,deposit
rows=[]
x,w=roots_laguerre(128)
for species,a,b,L,rho in [('rain',841.9,.8,.0005,1000.),('snow',11.72,.41,.0007,100.),('constant',5.,0.,.0005,1000.)]:
 for B in [32,48,64,96]:
  m,D,V=setup(B);D=np.cbrt(6*m/(np.pi*rho));v=a*D**b
  N=np.zeros(B);ov=np.zeros(2)
  for nn,dd in zip(w,x*L):deposit(N,ov,float(nn),float(np.pi/6*rho*dd**3),m)
  mi=np.dot(N,m)+ov[0];ni=N.sum()+ov[1]
  for n in [10,40,160]:
   dz=1000/n;cell=np.repeat(N[None,:]/n,n,axis=0);g=np.zeros(B);t=0.
   for target in [10.,40.,120.,300.]:
    while t<target-1e-10:
     dt=min(2.,.4*dz/max(v),target-t)
     transfer=cell*v*dt/dz;cell-=transfer;cell[:-1]+=transfer[1:];g+=transfer[0];t+=dt
    fn=quad(lambda x: min(a*(L*x)**b*t/1000,1.)*math.exp(-x),0,60,epsabs=1e-11)[0]
    fm=quad(lambda x: min(a*(L*x)**b*t/1000,1.)*math.exp(-x)*x**3/6,0,60,epsabs=1e-11)[0]
    nref=np.dot(N,np.minimum(v*t/1000,1.));mref=np.dot(N*m,np.minimum(v*t/1000,1.))
    rows.append(dict(species=species,B=B,n=n,time_s=t,N_ref=fn,M_ref=fm,N_bin_ballistic=float(nref/ni),M_bin_ballistic=float(mref/mi),N_FV=float(g.sum()/ni),M_FV=float(np.dot(g,m)/mi),mass_relative=float(abs(np.dot((g+cell.sum(0)),m)+ov[0]-mi)/mi),number_relative=float(abs(g.sum()+cell.sum()+ov[1]-ni)/ni),overflow_mass_relative=float(ov[0]/mi)))
json.dump(rows,open('sorting-controls.json','w'),indent=2)
print('sorting',len(rows),'fine max abs',max(max(abs(x['N_FV']-x['N_ref']),abs(x['M_FV']-x['M_ref'])) for x in rows if x['B']==96 and x['n']==160),'mass',max(x['mass_relative'] for x in rows),'number',max(x['number_relative'] for x in rows))
