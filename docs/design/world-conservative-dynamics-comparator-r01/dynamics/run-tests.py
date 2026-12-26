import numpy as np,json,pathlib,hashlib
import solver as s
P=pathlib.Path(__file__).parent
tests=[];details={};data={}
def test(name,ok,evidence):
 tests.append({'id':name,'passed':bool(ok),'evidence':evidence})
 assert ok,(name,evidence)
def grid(ny,nx,Lx,Ly):
 x=(np.arange(nx)+.5)*Lx/nx;y=(np.arange(ny)+.5)*Ly/ny;return np.meshgrid(x,y),Lx/nx,Ly/ny
# 1. Well-balanced static equilibria, including extreme elevation.
(X,Y),dx,dy=grid(48,64,640e3,480e3)
z=8500*(.5+.5*np.sin(2*np.pi*X/640e3)*np.cos(2*np.pi*Y/480e3))
phi=s.G*z
for name,h in [('flat',np.zeros_like(phi)),('mountain',phi)]:
 U=s.state(s.hydrostatic(h),q=.008)
 V,r,frames=s.evolve(U,h,dx,dy,3600.)
 m,u,v,q=s.primitives(V);vmax=float(np.max(np.hypot(u,v)));dp=float(np.max(abs(s.pressure(V)-s.pressure(U))))
 test('hydrostatic_rest_'+name,vmax<1e-7 and dp<1e-7,{'max_speed_m_s':vmax,'max_pressure_change_Pa':dp,'steps':r['steps'],'mass_relative_delta':r['mass_rel_delta']})
 details[name]=r
 data['mountain_z_m']=z;data['rest_pressure_initial_Pa']=s.pressure(U);data['rest_pressure_final_Pa']=s.pressure(V);data['rest_speed_m_s']=np.hypot(u,v)
# 2. Pressure pulse and passive vapor tracer; fixed flat domain, no forcing.
(X,Y),dx,dy=grid(64,96,960e3,640e3)
xx=(X-480e3)/90e3;yy=(Y-320e3)/90e3
m=s.M0*(1+.015*np.exp(-.5*(xx*xx+yy*yy)));tr=.002+.009*np.exp(-.5*(((X-300e3)/70e3)**2+((Y-300e3)/90e3)**2))
U=s.state(m,q=tr);phi=np.zeros_like(m)
V,diag=s.step(U,phi,dx,dy,s.max_dt(U,dx,dy)*.5);_,u,v,_=s.primitives(V)
right=(X>480e3)&(X<590e3)&(abs(Y-320e3)<50e3);left=(X<480e3)&(X>370e3)&(abs(Y-320e3)<50e3)
test('pressure_gradient_accelerates_outward',float(u[right].mean())>0 and float(u[left].mean())<0,{'east_mean_u':float(u[right].mean()),'west_mean_u':float(u[left].mean())})
V,r,frames=s.evolve(U,phi,dx,dy,3600.,f=0.,snapshots=[900.,1800.,2700.])
m2,u,v,q=s.primitives(V);mom=float(max(abs(V[1].sum()-U[1].sum()),abs(V[2].sum()-U[2].sum()))/(U[0].sum()*s.C))
test('flat_air_mass_vapour_and_momentum_conserved',max(abs(r['mass_rel_delta']),abs(r['tracer_rel_delta']))<1e-12 and mom<1e-11,{'relative_air_mass':r['mass_rel_delta'],'relative_vapour':r['tracer_rel_delta'],'relative_flat_momentum':mom})
test('flat_local_mass_and_tracer_flux_identity',r['max_local_mass_residual_kg_m2']<1e-10 and r['max_local_tracer_residual_kg_m2']<1e-10,{'mass_residual':r['max_local_mass_residual_kg_m2'],'vapour_residual':r['max_local_tracer_residual_kg_m2']})
test('flat_positivity_range',r['minimum_mass']>0 and r['q_min']>=float(tr.min())-1e-12 and r['q_max']<=float(tr.max())+1e-12,{'min_mass':r['minimum_mass'],'q_min':r['q_min'],'q_max':r['q_max']})
test('CFL_adaptive_bound',r['max_CFL']<=.4+1e-12,r['max_CFL'])
try:s.step(U,phi,dx,dy,s.max_dt(U,dx,dy)*1.01);bad=False
except ValueError:bad=True
test('excess_CFL_rejected',bad,{'attempt':1.01})
details['pressure_pulse']=r
data['pulse_X_m']=X;data['pulse_Y_m']=Y;data['pulse_seconds']=np.array(r['snapshot_seconds']);data['pulse_states']=frames
# Same pressure wave with uniform q, exact passive concentration.
U2=s.state(m,q=.008);V2,r2,_=s.evolve(U2,phi,dx,dy,1800.)
qerr=float(np.max(abs(V2[3]/V2[0]-.008)))
test('uniform_q_under_pressure_wave',qerr<1e-12,qerr)
# Shift equivariance across longitude seam, where all faces periodic.
Ur=np.roll(U,17,axis=2);a,_,_=s.evolve(U,phi,dx,dy,600.);b,_,_=s.evolve(Ur,np.roll(phi,17,axis=1),dx,dy,600.)
shift=float(np.max(abs(np.roll(a,17,axis=2)-b)));test('periodic_seam_shift_equivariant',shift<1e-8,shift)
# 3. Acoustic wave refinement, analytic small-amplitude traveling solution.
errors=[];wave_data=[]
for nx in [64,128,256]:
 L=640e3;(X,Y),dx,dy=grid(1,nx,L,dx if False else L)
 eps=1e-4;w=eps*np.sin(2*np.pi*X/L)
 U=s.state(s.M0*(1+w),u=s.C*w,q=.008);period=L/s.C
 V,r,_=s.evolve(U,np.zeros_like(X),dx,dy,period)
 error=float(np.sqrt(np.mean(((V[0]-U[0])/(s.M0*eps))**2)));errors.append(error)
 details['acoustic_'+str(nx)]={'relative_L2_of_linear_amplitude':error,'steps':r['steps'],'mass_relative_delta':r['mass_rel_delta']}
 wave_data.append((nx,X.ravel(),(V[0].ravel()/s.M0-1)/eps))
orders=[float(np.log2(errors[i]/errors[i+1]))for i in range(2)]
test('linear_acoustic_spatial_refinement',errors[2]<errors[1]<errors[0] and min(orders)>=.65,{'n':[64,128,256],'relative_L2_errors':errors,'observed_orders':orders})
for nx,x,v in wave_data:data['acoustic_x_'+str(nx)]=x;data['acoustic_solution_'+str(nx)]=v
# 4. Coriolis isolated rotation; no claim full f-plane balanced numerical state.
f=1e-4;U=s.state(np.full((4,4),s.M0),u=10.,v=3.,q=.01);V=s.rotate(U,2*np.pi/f,f)
err=float(np.max(abs(V-U)));test('coriolis_inertial_period_identity',err<1e-8,err)
V=s.rotate(U,900.,f);speed0=np.hypot(U[1],U[2]);speed1=np.hypot(V[1],V[2]);test('coriolis_rotation_preserves_momentum_magnitude',float(np.max(abs(speed1-speed0)))<1e-8,float(np.max(abs(speed1-speed0))))
# 5. Time refinement for smooth pressure pulse; compare to finer fixed CFL run over same physical time.
(X,Y),dx,dy=grid(32,48,480e3,320e3)
m=s.M0*(1+.004*np.sin(2*np.pi*X/480e3)*np.cos(2*np.pi*Y/320e3))
U=s.state(m,q=.008);phi=np.zeros_like(m);Vs=[]
for fct in [1,.5,.25,.125]:
 V,r,_=s.evolve(U,phi,dx,dy,900.,factor=fct);Vs.append(V)
errs=[float(np.sqrt(np.mean(((v[0]-Vs[-1][0])/s.M0)**2))) for v in Vs[:-1]]
test('time_refinement_same_grid_same_duration',errs[2]<errs[1]<errs[0],{'relative_L2_errors_vs_dt1_8':errs})
# 6. Sphere equal-area fixed face wind, evolving air mass and water. This is not the momentum solver.
H,W=48,96;mu=(np.arange(H)+.5)*2/H-1;lon=(np.arange(W)+.5)*2*np.pi/W;X,Y=np.meshgrid(lon,mu);m0=np.full((H,W),s.M0);w0=m0*.008
for name,convergent in [('divfree',False),('convergent',True)]:
 u,v=s.sphere_flow(H,W,convergent);m=m0.copy();w=w0.copy();area,el,nl=s.spherical_geometry(H,W)
 maxm=maxq=maxp=0.;maxc=0.;t=0;steps=0;frames=[m.copy()];target=21600.
 while t<target-1e-9:
  _,_,_,_,_,out=s.sphere_flux(m,w/m,u,v);dt=min(target-t,s.CFL/max(out.max(),1e-12));m,w,q=s.sphere_step(m,w,u,v,dt);t+=dt;steps+=1
  maxm=max(maxm,q['mass_cell_residual']);maxq=max(maxq,q['tracer_cell_residual']);maxp=max(maxp,q['north_south_pole_flux']);maxc=max(maxc,q['CFL'])
  if steps%10==0:frames.append(m.copy())
 er=float(np.max(abs(m-m0))/s.M0);qe=float(np.max(abs(w/m-.008)));mr=float((m.sum()-m0.sum())/m0.sum());wr=float((w.sum()-w0.sum())/w0.sum());pc=float(np.max(abs(s.G*(m-m0))))
 test('sphere_'+name+'_global_mass_vapour',abs(mr)<1e-12 and abs(wr)<1e-12,{'air_relative':mr,'vapour_relative':wr})
 test('sphere_'+name+'_closed_poles_local_continuity',maxp==0 and maxm<1e-10 and maxq<1e-10,{'pole_flux_kg_s':maxp,'mass_local_kg_m2':maxm,'vapour_local_kg_m2':maxq})
 test('sphere_'+name+'_uniform_q',qe<1e-12,qe)
 if convergent:test('sphere_convergent_pressure_evolves',pc>1.,{'max_surface_pressure_change_Pa':pc})
 else:test('sphere_discrete_divergence_free_rest_mass',er<1e-12,er)
 details['sphere_'+name]={'steps':steps,'time_s':t,'relative_M_change_max':er,'relative_total_air':mr,'relative_total_vapour':wr,'local_air_residual_kg_m2':maxm,'local_vapour_residual_kg_m2':maxq,'max_CFL':maxc,'pressure_change_Pa':pc}
 data['sphere_'+name+'_initial_Pa']=s.G*m0;data['sphere_'+name+'_final_Pa']=s.G*m;data['sphere_'+name+'_u_e']=u;data['sphere_'+name+'_v_n']=v
 data['sphere_'+name+'_vapour_final']=w
# Sphere variable tracer across seam/latitude, same mass flow.
u,v=s.sphere_flow(H,W,True);q0=.003+.01*np.exp(-((Y-.1)/.25)**2)*(1+np.cos(X))/2
m=m0.copy();w=m*q0
_,_,_,_,_,out=s.sphere_flux(m,w/m,u,v);dt=s.CFL/out.max()
a,b,_=s.sphere_step(m,w,u,v,dt)
shift=9;aa,bb,_=s.sphere_step(np.roll(m,shift,1),np.roll(w,shift,1),np.roll(u,shift,1),np.roll(v,shift,1),dt)
ce=max(float(np.max(abs(np.roll(a,shift,1)-aa))),float(np.max(abs(np.roll(b,shift,1)-bb))))
test('sphere_longitude_seam_equivariance',ce<1e-10,ce)
test('sphere_variable_tracer_positivity',float((b/a).min())>=q0.min()-1e-12 and float((b/a).max())<=q0.max()+1e-12,{'q_min':float((b/a).min()),'q_max':float((b/a).max())})
np.savez_compressed(P/'benchmark-arrays.npz',**data)
report={'scope':'small conservative numerical design trial, no actual weather, energy balance, vertical dynamics or spherical momentum solver', 'tests':tests,'passed':sum(x['passed']for x in tests),'n':len(tests),'details':details,'array_sha256':hashlib.sha256((P/'benchmark-arrays.npz').read_bytes()).hexdigest(),'solver_sha256':hashlib.sha256((P/'solver.py').read_bytes()).hexdigest(),'array_digests':{k:hashlib.sha256(np.asarray(v).tobytes()).hexdigest()for k,v in data.items()}}
(P/'test-review.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'passed':report['passed'],'n':report['n'],'acoustic':errors,'time':errs,'sphere':{x:details['sphere_'+x]for x in ['divfree','convergent']},'rest':{x:[t['evidence']for t in tests if t['id']=='hydrostatic_rest_'+x][0]for x in ['flat','mountain']}},indent=2))
