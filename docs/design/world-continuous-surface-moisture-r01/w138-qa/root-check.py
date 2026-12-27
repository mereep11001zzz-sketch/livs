R0=ROOT/'w138-root'
if (R0/'box-results.json').exists():
 r=read(R0/'box-results.json');ck('root exact prior W129 EOS',sha(ROOT/'w129-air/moist125.py')==r['source_sha256'])
 # Independent random seed and state distribution: compare C++ scalar compiled to W129 prior Python vector.
 import sys
 sys.path.insert(0,str(ROOT/'w129-air'));import moist125 as eos
 exe='/tmp/w138-independent-qa-eos';subprocess.run(['g++','-std=c++17','-O2',str(R0/'moist-exchange.cpp'),'-o',exe],check=True)
 rng=np.random.default_rng(218138);D=rng.uniform(.5,1.6,96);T=rng.uniform(220,330,96);W0=rng.uniform(.0001,.034,96);V=np.minimum(W0,eos.rsat(T));C=W0-V;E=eos.internal(T,D,V,np.where(T>=eos.T0,C,0),np.where(T<eos.T0,C,0))
 # include triple plateau and dry limit separately
 Wt=np.full(17,.025);Vt=eos.rsat(eos.T0);Lt=(Wt-Vt)*np.linspace(0,1,17);Et=eos.internal(eos.T0,1,Vt,Lt,Wt-Vt-Lt)
 D=np.r_[D,np.ones(17)];W0=np.r_[W0,Wt];E=np.r_[E,Et]
 buf=io.StringIO();np.savetxt(buf,np.c_[D,W0,E],fmt='%.17g');out=np.loadtxt(io.StringIO(subprocess.check_output([exe,'eos'],input=buf.getvalue(),text=True)),delimiter=',')
 py=eos.equilibrium(D,W0,E);ref=np.column_stack([py[k] for k in ['T','v','l','i','p','RH','U']])
 ck('root independent C++ EOS against W129 new 113 cases',np.allclose(out,ref,rtol=1e-9,atol=1e-8),np.max(abs(out-ref),axis=0).tolist())
 ds=rows(R0/'box-daily.csv');ss=rows(R0/'box-summary.csv')
 groups=collections.defaultdict(list)
 for x in ds:groups[x['symmetric'],float(x['dt_h'])].append(x)
 ck('root 10 closure cases,56 days 3boxes',len(groups)==10 and len(ds)==10*56*3 and len(ss)==10)
 for key,rr in groups.items():
  s=next(x for x in ss if x['symmetric']==key[0] and float(x['dt_h'])==key[1]);rr.sort(key=lambda x:(int(x['day']),int(x['box'])))
  name='root '+str(key)
  ck(name+' all daily reported residuals finite threshold',max(abs(float(x['water_error_mm'])) for x in rr)<1e-8 and max(abs(float(x['energy_error_J_m2'])) for x in rr)<1e-4 and all(float(x['T_K'])>0 and float(x['snow_mm'])>=0 for x in rr))
  old={}
  for x in rr:
   k=x['box'];ck(name+' day '+x['day']+' box '+k+' cumulative nondecreasing P,E',k not in old or float(x['precip_mm'])>=old[k][0]-1e-8 and float(x['evap_mm'])>=old[k][1]-1e-8);old[k]=(float(x['precip_mm']),float(x['evap_mm']))
  last=[x for x in rr if x['day']=='56'];ck(name+' summary final P/E snapshots',all(abs(float(x['precip_mm'])-float(s[k]))<1e-9 for x,k in zip(last,['ocean_P_mm','coast_P_mm','highland_P_mm'])) and abs(float(last[2]['evap_mm'])-float(s['highland_ET_mm']))<1e-9)
 for sy in ['0','1']:
  xx=sorted([x for x in ss if x['symmetric']==sy],key=lambda x:float(x['dt_h']),reverse=True)
  errs=[abs(float(a['highland_P_mm'])-float(b['highland_P_mm']))/float(b['highland_P_mm'])*100 for a,b in zip(xx,xx[1:])]
  pending('root '+sy+' temporal convergence/physical weather',{'highland_P_relative_step_differences_pct':errs,'note':'residuals and EOS do not validate actual atmosphere; observed dt sensitivity, no approved tolerance; local absolute water/energy ledger not exported in daily rows'})
