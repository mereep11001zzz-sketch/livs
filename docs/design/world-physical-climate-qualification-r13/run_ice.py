import json,subprocess,itertools,math,numpy as np
from ice_model import *
def write(name,rows):json.dump(rows,open(name,'w'),indent=2)
# 8 habits, every other data node strictly withheld, alternate linear/pchip
geom=[];speed_input=[]
for h,t in TABLE.items():
 d=np.array(t['D_um'])*1e-6;mass=np.array(t['V_um3'])*1e-18*RHO_I;area=np.array(t['A_um2'])*1e-12
 keep=np.unique(np.r_[np.arange(0,len(d),2),len(d)-1]);hold=np.setdiff1d(np.arange(len(d)),keep)
 for j in hold:
  for mode in (False,True):
   m,a=habit_geometry(h,d[j],keep,mode)
   geom.append(dict(habit=h,D=float(d[j]),method='pchip' if mode else 'loglinear',mass_ref=float(mass[j]),area_ref=float(area[j]),mass=m,area=a,mass_rel=abs(m/mass[j]-1),area_rel=abs(a/area[j]-1)))
 for x in (50,100,300,1000,3000,8000):
  m,a=habit_geometry(h,x*1e-6)
  for T,p in ((243.15,50000),(263.15,80000),(273.15,100000)):speed_input.append(dict(habit=h,D=x*1e-6,m=m,A=a,T=T,p=p))
write('geometry-holdout.json',geom)
res=subprocess.run(['node','hw10_reference.js'],input=json.dumps(speed_input),text=True,capture_output=True,check=True)
vs=[json.loads(x) for x in res.stdout.splitlines()]
sr=[]
for x,y in zip(speed_input,vs):
 v=speed(x['m'],x['D'],x['A'],x['T'],x['p'])
 sr.append(dict(x,reference=y['v'],candidate=v,rel=abs(v/y['v']-1),bulk_density=x['m']/(math.pi/6*x['D']**3),area_ratio=x['A']/(math.pi/4*x['D']**2)))
write('speed-results.json',sr)
# independent compiled density & bulk state. Restrict to mixing-ratio units for bulk routine.
inp=[];drows=[]
for T,D,v,rho in itertools.product([238.15,253.15,263.15,270.15,273.1495],[5e-6,20e-6,50e-6],[0.,.5,2.,8.],[100.,400.,900.]):
 m=1e-4;mr=2e-5;vr=mr/rho;inp.append((T,D,v,m,mr,vr));drows.append(dict(T=T,D=D,v=v,rho=rho,candidate=deposition_density(T,D,v),bulk_candidate=mr/vr))
q=subprocess.run(['./p3_reference'],input='\n'.join(' '.join(map(str,x)) for x in inp)+'\n',text=True,capture_output=True,check=True)
for x,line in zip(drows,q.stdout.splitlines()):
 ref,mr,vr,rho=map(float,line.split());x.update(reference=ref,abs_density_difference=abs(x['candidate']-ref),bulk_reference=rho,bulk_abs_error=abs(rho-x['bulk_candidate']))
write('density-results.json',drows)
# evolving rime state: two habits and 3 deposition environments, growth steps, aggregate
growth=[];event=[]
for h,T,drop,v in itertools.product(['plate','column_8elements','solid_column','droxtal'],[253.15,263.15,271.15],[10e-6,30e-6],[.5,2.]):
 m,a=habit_geometry(h,1e-3);ice=Ice(m,0,0,h);M=ice.mass;energy=0;vol=0
 for k in range(6):
  g=ice.geometry();growth.append(dict(habit=h,T=T,drop=drop,vimpact=v,step=k,dry=ice.dry,rime=ice.rime,rvol=ice.rvol,heat=energy,mass=ice.mass,**g,V=speed(ice.mass,g['D'],g['A'],T,80000)))
  if k<5:
   ice,dm,E=ice.accrete(.2*M,T,drop,v);energy+=E;vol+=dm/deposition_density(T,drop,v)
 event.append(dict(habit=h,T=T,mass_error=abs(ice.mass-2*M)/M,volume_error=abs(ice.rvol-vol)/max(vol,1e-40),heat_error=abs(energy-M*LF)/max(M*LF,1e-40)))
write('rime-evolution.json',growth);write('event-controls.json',event)
# same reference mass and geometry, aggregation with explicit habit change, thermal cap, fragmentation
events=[];fragrows=[]
for h in ('plate','column_8elements','solid_column','droxtal'):
 m,_=habit_geometry(h,1e-3); a=Ice(m,0,0,h); a,_,_=a.accrete(.3*m,263.15,20e-6,1.)
 b=Ice(m*.7,0,0,h); b,_,_=b.accrete(.1*m,253.15,10e-6,.5)
 joined=a.join(b,'column_8elements');gg=joined.geometry()
 capped,dm,E=a.accrete(m,272.15,20e-6,1.,heat_capacity_J_per_K=.1*m*LF)
 events.append(dict(habit=h,aggregation_mass_error=abs(joined.mass-a.mass-b.mass)/(a.mass+b.mass),aggregation_rime_error=abs(joined.rime-a.rime-b.rime)/(a.mass+b.mass),aggregation_volume_error=abs(joined.rvol-a.rvol-b.rvol)/(a.rvol+b.rvol),thermal_error=abs(dm-.1*m)/m,geometry=gg))
 for v,A,eta,W in itertools.product([0.,.5,1.5,3.,6.],[1e5,1e6,1e7],[.01,.1],[.05,.3]):
  l,big,f,n,ds=fragment(a,b,v,A,min(a.mass,b.mass)*.001,eta,W)
  mm=a.mass+b.mass;rr=a.rime+b.rime;rv=a.rvol+b.rvol
  fragrows.append(dict(habit=h,v=v,A=A,eta=eta,W=W,**ds,old_extra=max(0,min(.2,.2*(v-1.5)/1.5)),mass_error=abs(l.mass+big.mass+n*f.mass-mm)/mm,rime_error=abs(l.rime+big.rime+n*f.rime-rr)/mm,vol_error=abs(l.rvol+big.rvol+n*f.rvol-rv)/rv))
write('aggregation-controls.json',events);write('fragment-results.json',fragrows)
# edge cases from R12, exact cohort preserving boundary, same numerical domain
edges=json.load(open('edge-results.json'))
for x in edges:
 M=math.pi/6*100*.02**3;p=np.geomspace(math.pi/6*1000*(.5e-6)**3,M,x['B'])
 c=Cohorts(p);c.add(1,x['initial_mass_ratio']*M);c.grow(x['increment_ratio']*M);m,n=c.totals()
 x['cohort_overflow_ratio']=sum(n*m for n,m in c.overflow)/M
 x['cohort_mass_error']=abs(m/M-x['initial_mass_ratio']-x['increment_ratio']);x['cohort_number_error']=abs(n-1)
write('edge-comparison.json',edges)
print('geom',len(geom),'speed',len(sr),'density',len(drows),'rime',len(growth),'frag',len(fragrows),'edges',len(edges))
