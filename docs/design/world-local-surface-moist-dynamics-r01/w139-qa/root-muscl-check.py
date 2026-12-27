D=ROOT/'w139-root'
if (D/'muscl-dynamics-summary.csv').exists() and (D/'muscl-dynamics-summary.csv').stat().st_size:
 p=rows(D/'muscl-dynamics-profile.csv');s=rows(D/'muscl-dynamics-summary.csv');groups=collections.defaultdict(list)
 for r in p:groups[(int(r['scenario']),int(r['n']),float(r['cfl']))].append(r)
 ck('MUSCL dynamics complete matched 15 cases',len(groups)==15 and len(s)==15 and sum(len(v) for v in groups.values())==len(p))
 for r in s:
  sc=int(r['scenario']);N=int(r['n']);cf=float(r['cfl']);name=f'MUSCL 1D dynamics sc{sc} n{N} cfl{cf}';g=groups[sc,N,cf];dx=20000/N;x=np.array([float(z['x_m']) for z in g]);a=lambda k:np.array([float(z[k]) for z in g]);w=a('vapor')+a('cloud');SW=a('surface_water');T=a('final_T');u=a('velocity');P1=a('final_P');Rain=a('rain');Evap=a('evap');T0=a('initial_T');P0=a('initial_P')
  ck(name+' exact mesh/log positions',len(g)==N and np.allclose(x,(np.arange(N)+.5)*dx,rtol=0,atol=1e-8))
  if sc==0:w0=np.full(N,.008);d0=np.full(N,1.1)
  elif sc==1:w0=np.zeros(N);d0=1.1*(1+.0001*np.sin(2*np.pi*x/20000))
  elif sc==2:w0=.008+.012*np.exp(-((x-7000)/2300)**2);d0=np.full(N,1.1)
  elif sc==3:w0=.009+.008*np.exp(-((x-4000)/2000)**2);d0=np.full(N,1.12)
  else:w0=.006+.0015*np.sin(2*np.pi*x/20000);d0=np.full(N,1.1)
  d=(P1/T-461.5*a('vapor'))/287.05
  ck(name+' independent final dry and total water conservation',abs((d-d0).sum()*dx)<1e-6 and abs((w+SW-w0-.04).sum()*dx)<1e-6,{'dry_err':float((d-d0).sum()*dx),'water_err':float((w+SW-w0-.04).sum()*dx)})
  ck(name+' finite and surface per-cell water source continuity',np.isfinite(d).all() and np.min(d)>0 and np.min(w)>=0 and np.min(SW)>=0 and np.max(abs(SW-.04-Rain+Evap))<1e-10)
  ck(name+' independent rainfall evaporation aggregate',abs(Rain.sum()*dx-float(r['rain_kg_m2']))<1e-8 and abs(Evap.sum()*dx-float(r['evap_kg_m2']))<1e-8)
  ck(name+' reported residuals finite',all(abs(float(r[k]))<tol for k,tol in [('dry_err',1e-6),('water_err',1e-6),('momentum_err',1e-6),('energy_err',.01)]) and float(r['max_rh'])<=1+1e-10)
  if sc==4:
   exact=.006+.0015*np.sin(2*np.pi*(x-12*60)/20000);ck(name+' independent advective exact L1',abs(np.mean(abs(w-exact))-float(r['analytic_L1']))<1e-13)
  elif sc==1:
   c=np.sqrt(1.4*287.05*290);exact=-c*.0001*np.cos(2*np.pi*x/20000)*np.sin(2*np.pi*c*60/20000);ck(name+' independent linear acoustic L1',abs(np.mean(abs(u-exact))-float(r['analytic_L1']))<1e-13)
  elif sc==0:ck(name+' uniform state exactly preserved',np.max(abs(T-T0))<1e-10 and np.max(abs(P1-P0))<1e-8 and np.max(abs(u-7))<1e-12)
 for sc in [1,4]:
  a=sorted((r for r in s if int(r['scenario'])==sc),key=lambda r:int(r['n']));err=[float(r['analytic_L1']) for r in a];ck('MUSCL dynamics sc'+str(sc)+' L1 grid refinement decreases',len(err)==3 and all(a>b for a,b in zip(err,err[1:])),err)
 for sc in [2,3]:
  a=sorted((r for r in s if int(r['scenario'])==sc and abs(float(r['cfl'])-.35)<1e-8),key=lambda r:int(r['n']));err=[float(r['rain_kg_m2']) for r in a];pending('MUSCL dynamics sc'+str(sc)+' real-weather validity and numerical grid convergence',{'candidate_rain_kg_m2':err,'scope':'1-D periodic synthetic test; no validated physical forcing or measurement threshold'})
 pending('MUSCL dynamics independently reconstructible momentum/energy whole system','profiles lack surface momentum energy and separate condensed phase; reported residuals only')
else:pending('MUSCL dynamics final files not present','producer running')
