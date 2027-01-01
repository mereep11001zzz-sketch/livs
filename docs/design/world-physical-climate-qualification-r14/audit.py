import pathlib,json,math,numpy as np
p=pathlib.Path(__file__).resolve().parent
def read(n):return json.loads((p/n).read_text())
rows=[]
def gate(name,ok,actual,criteria):rows.append(dict(name=name,status='PASS' if ok else 'FAIL',actual=actual,criteria=criteria))
a=read('column-results.json');M=read('matrix.json');c=read('controls-results.json');ref=read('R10-matched-ground.json');r12=read('sectional-results.json');bounded=read('bounded-results.json')
def find(ca,mode=1,shape='bounded',n=80,B=48,dt=2.5,habit='column_8elements',collision_mode=0):
 return next((x for x in a if (x['case'],x['mode'],x['shape'],x['n'],x['B'],x['dtcap'],x['habit'],x['collision_mode'])==(ca,mode,shape,n,B,dt,habit,collision_mode)),None)
def wrf(ca):return next(x['WRF'] for x in ref if x['case']==ca and x['n']==80 and x['dtcap']==2.5)
gate('matrix attempted and recorded',len(a)==len(M),dict(expected=len(M),recorded=len(a)), 'all matrix cases accounted for; not necessarily complete')
gate('chipping work capped at 10% of collision energy',all(x['ledger'][15]<=.1*x['ledger'][16]+1e-15 for x in a if x['mode']==2),max((x['ledger'][15]/max(x['ledger'][16],1e-30) for x in a if x['mode']==2),default=0.),'exploratory R13 energy cap, not experimental validation')
gate('all columns ran full 1800 s',all(x['completed'] for x in a) and len(a)==len(M),sum(x['completed'] for x in a),'R12 1800s criterion, genuine initial overflow stops kept')
for k in ['water_relative','energy_relative','number_relative','rime_relative','rime_volume_relative']:
 e=max(x[k] for x in a);gate('ledger '+k,e<=1e-10,e,'frozen R12 1e-10 (rime mass/volume use same tolerance), recorded steps')
r=max(x['machine_trace_mass'] for x in a);gate('numerical trace mass negligible',r<1e-20,r,'machine-scale residual not physical overflow; numerical criterion')
r=max(x['machine_trace_number'] for x in a);gate('numerical trace number negligible',r<1e-20,r,'machine trace count (absolute m^-2)')
for kind in ['edge','fallout','phase','riming_pair','vapor_state','geometry']:
 z=[x for x in c if x['kind']==kind];e=max(v for x in z for k,v in x.items() if k.endswith('error'));gate('local '+kind,e<=1e-10,e,'frozen R12 1e-10 for exact arithmetic local checks')
for x in c:
 if x['kind']=='merge_second_moment':gate('within-bin second moment B'+str(x['B']),x['worst_error']<=.03,x['worst_error'],'R12 3% moment tolerance, manufactured near-edge unequal/equal mixtures')
z=read('cancellation-results.json')
gate('gather before scatter exact trace preservation',max(z[1]['relative_error'])<=1e-10 and max(z[0]['relative_error'])>.99,[z[0]['relative_error'],z[1]['relative_error']],'paired original/fixed manufactured cancellation; preserve every component')
t=next(x for x in c if x['kind']=='tiny_true_overflow');gate('machine trace never masks real overflow',t['physical_overflow']>0 and t['trace_number']==0,t,'even tiny above physical mass limit classified separately')
t=next(x for x in c if x['kind']=='orphan_v4');gate('orphan count remains in trace ledger',t['valid'] and t['retained_count']>0 and t['live_count']==0,t,'exact-zero mass count residue stays accounted')
z=read('invalid-state-results.json');gate('inconsistent tiny orphan preserved and non-negligible invalid state refused',z[0]['valid'] and z[0]['trace']==z[0]['input_mass'] and not z[1]['valid'] and z[1]['live']==z[1]['input_mass'],z,'no positive water deletion; only explicitly machine-scale orphan allowed')
t=next(x for x in c if x['kind']=='exact_full_evaporation');gate('exact full evaporation',t['mass']==0 and t['count']==0 and t['dissolved']==1 and abs(t['transfer']+1e-8)<1e-20,t,'complete loss of particle mass tracked as vapor and count dissolution')
# final saved finite state check, including correct interval index and rime positivity.
state_bad=[];density_min=1e99;density_max=0.;maxbin=0.
with np.load(p/'column-profiles.npz') as z:
 for x in a:
  k=x['key'];X=z[k+'-state'];b=z[k+'-interval_edges'];n,m,r,v=X.transpose(3,0,1,2);good=(n>0)&(m>0)
  bad=not np.isfinite(X).all() or (X<0).any() or (r>m*(1+1e-10)).any() or (((n<=0)&(m>0))|((m<=0)&(n>0))).any()
  i=np.argwhere(good)
  if len(i):
   d=np.divide(m,n,out=np.zeros_like(m),where=good)
   up=np.broadcast_to(b,d.shape);lo=np.broadcast_to(np.r_[0,b[:-1]],d.shape)
   viol=np.maximum(np.maximum((d-up)/np.maximum(up,1e-300),(lo-d)/np.maximum(lo,1e-300)),0)
   e=float(viol[good].max());maxbin=max(maxbin,e)
   if e>1e-10:bad=True
  k2=(r>0)&(v>0)
  if np.any((r>0)!=(v>0)):bad=True
  if np.any(k2):
   rr=r[k2]/v[k2];density_min=min(density_min,float(rr.min()));density_max=max(density_max,float(rr.max()))
   if rr.min()<50*(1-1e-10) or rr.max()>900*(1+1e-10):bad=True
  if bad:state_bad.append(k)
gate('saved state interval and rime consistency',not state_bad,dict(bad=state_bad,max_bin_violation=maxbin,min_rime_density=density_min if density_min<1e99 else None,max_rime_density=density_max),'mass/number interval, nonnegative, rime subset and density range')
snow=['cold_snow','warm_nose_snow','dry_snow'];comparison=[]
for ca in ['clear','warm_cloud','supercooled_unseeded','mixed_seeded','cold_snow','warm_nose_snow','dry_snow','homogeneous_cold']:
 sh='bounded' if ca in snow else 'gamma'
 rr=next(x for x in r12 if x['case']==ca and x['n']==80 and x['B']==48 and x['dtcap']==2.5 and x['mode']==0 and x['breakup'] and not x['ice_breakup'] and x['shape']=='gamma' and x['diffusion'])
 bb=next((x for x in bounded if x['case']==ca and x['n']==80 and x['B']==48),None)
 refs=next(x for x in ref if x['case']==ca and x['n']==80 and x['dtcap']==2.5)
 row=dict(case=ca,WRF=refs['WRF'],R10=refs['R10_moment'],R12=rr,R12_bounded=bb,A=find(ca,0,sh),B=find(ca,1,sh),C=find(ca,2,sh))
 comparison.append(row)
 x=row['B'];gate('ground reference '+ca,x is not None and x['completed'] and abs(x['ground_total']-refs['WRF'])<=.05,dict(WRF=refs['WRF'],R14=None if x is None else x['ground_total'],complete=bool(x and x['completed'])),'R12 absolute surface precipitation difference <=0.05 kg/m²; stopped output never treated as full ground value')
 if ca in snow:gate('bounded snow full run '+ca,bool(x and x['completed']),None if x is None else x['time_s'],'1800 world seconds, unchanged upper mass guard')
 # global geometry qualification not established; quantify support fraction.
 if x and x['max_unsupported_ice_mass_fraction']>0:gate('dry geometry supported '+ca,False,x['max_unsupported_ice_mass_fraction'],'any unsupported proxy mass means no pure reference closure qualification')
json.dump(comparison,open(p/'comparison.json','w'),indent=2)
conv=[]
for ca in snow+['mixed_seeded']:
 sh='bounded' if ca in snow else 'gamma';base=find(ca,1,sh)
 checks=[('n40',40,48,2.5),('n160',160,48,2.5),('B32',80,32,2.5),('B64',80,64,2.5),('B96',80,96,2.5),('dt1.25',80,48,1.25)]
 for label,n,B,dt in checks:
  x=find(ca,1,sh,n,B,dt)
  ok=bool(base and x and base['completed'] and x['completed'])
  err=abs(x['ground_total']-base['ground_total']) if ok else None
  tol=max(.03,.1*abs(base['ground_total'])) if base else None
  gate('ground convergence '+ca+' '+label,ok and err<=tol,dict(error=err,tolerance=tol,base_time=base['time_s'] if base else None,time=x['time_s'] if x else None),'frozen R12 10% relative / .03 kg/m² absolute floor, both complete')
  conv.append(dict(case=ca,test=label,base=base['ground_total'] if base else None,ground=x['ground_total'] if x else None,error=err,tol=tol,complete=ok))
json.dump(conv,open(p/'convergence.json','w'),indent=2)
for ca in ['cold_snow','mixed_seeded']:
 sh='bounded' if ca in snow else 'gamma';base=find(ca,1,sh);x=find(ca,1,sh,habit='plate_10elements')
 gate('alternate habit full-column '+ca,bool(x and x['completed']),None if x is None else dict(time=x['time_s'],ground=x['ground_total'],overflow=x['overflow_kg']),'same limit and 1800s, no claim shape equivalence')
gate('actual rimed geometry, chip branching, mass distribution observations',False,'still exploratory closures','independent compatible observation and fragment distribution required')
gate('coupled radiation and global climate',False,'not rerun; R06 global failures remain','not claimed')
o=dict(passed=sum(x['status']=='PASS' for x in rows),failed=sum(x['status']=='FAIL' for x in rows),gates=rows,production_authorization=False)
(p/'audit-results.json').write_text(json.dumps(o,indent=2)+'\n')
print(o['passed'],o['failed'])
