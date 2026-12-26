import json, pathlib, sys, numpy as np
from parcel import *
from hashlib import sha256
HERE=pathlib.Path(__file__).parent
sys.path.insert(0,str(HERE.parent/'w125-moist'))
import moist
cases={'dry_conditional':(295,.008,0.),'moist_conditional':(295,.008,.98),'moist_stable':(295,.003,.98),'ice_stable':(255,.004,.98)}
results={}; data={}; gates={}
def check(name,passed,val):gates[name]={'pass':bool(passed),'value':val}
for name,args in cases.items():
 q,a,reason=motion(*args,dt=1.);q2,b,reason2=motion(*args,dt=.25)
 data[name]=a;data[name+'_fine']=b
 m=np.argmax(a[:,1]);m2=np.argmax(b[:,1]);
 zmax=a[m,1]; dz=abs(zmax-b[m2,1]); dv=abs(a[-1,2]-b[-1,2]);
 # Evaluate W125 EOS directly along actual parcel trajectory at its specific volume.
 alpha=a[:,11]; dry=(1-q)/alpha; water=q/alpha
 U=(a[:,3]+(1-q)*RD*T0-a[:,5]*alpha)/alpha
 eq=moist.equilibrium(dry,water,U)
 eo=max(np.max(abs(eq['T']-a[:,7])),np.max(abs(eq['p']-a[:,5]))/1e3)
 phase_err=max(np.max(abs(eq[k]-a[:,i]/alpha)) for k,i in [('v',8),('l',9),('i',10)])
 rel_e=np.ptp(a[:,14])/max(1,abs(a[0,14])); abs_e=np.ptp(a[:,14]);
 mass_error=np.max(abs(a[:,8:11].sum(1)-q)); rh_max=a[:,12].max()
 check(name+'_conservation',abs_e<1e-4 and mass_error<1e-13 and np.all(a[:,8:11]>=-1e-15) and rh_max<1+1e-10,[float(abs_e),float(mass_error),float(rh_max)])
 check(name+'_W125_eos',eo<1e-7 and phase_err<1e-10,[float(eo),float(phase_err)])
 check(name+'_time_refinement',dz<.1 and dv<.001 and reason==reason2,[float(dz),float(dv)])
 check(name+'_initial_match',abs(1/a[0,11]-a[0,6])<1e-10 and a[0,2]==8. and a[0,5]==100000.,[float(1/a[0,11]),float(a[0,6])])
 results[name]={'q_total':q,'reason':reason,'peak_z_m':float(zmax),'max_liquid_g_per_kg':float(a[:,9].max()*1e3),'max_ice_g_per_kg':float(a[:,10].max()*1e3),'duration_s':float(a[-1,0]),'final_w_mps':float(a[-1,2]),'initial_temperature_K':float(a[0,7]),'final_temperature_K':float(a[-1,7]),'final_cond_g_per_kg':float(a[-1,9:11].sum()*1e3),'max_abs_total_enthalpy_kinetic_gravity_drift_J_kg':float(abs_e),'max_relative_drift':float(rel_e),'fine_peak_z_m':float(b[m2,1]),'fine_end_w_mps':float(b[-1,2]),'W125_max_temp_error_K':float(np.max(abs(eq['T']-a[:,7]))),'W125_max_pressure_error_Pa':float(np.max(abs(eq['p']-a[:,5]))),'W125_max_phase_error_kg_m3':float(phase_err)}
# Dry exact pressure adiabat (not just matching another code).
a=data['dry_conditional']; Texact=a[0,7]*(a[:,5]/a[0,5])**(RD/CPD)
check('dry_analytic_temperature',np.max(abs(a[:,7]-Texact))<1e-7,float(np.max(abs(a[:,7]-Texact))))
a=data['moist_conditional'];d=data['dry_conditional'];
check('conditional_instability',results['moist_conditional']['reason']=='upper_bound' and results['dry_conditional']['reason']=='return' and a[-1,2]>a[0,2], [float(a[-1,2]),float(d[:,1].max())])
check('liquid_freeze_path',a[:,9].max()>0.003 and a[:,10].max()>0.003 and np.sum((a[:,9]>0)&(a[:,10]>0))>0,[float(a[:,9].max()),float(a[:,10].max()),int(np.sum((a[:,9]>0)&(a[:,10]>0)))])
for n in ['moist_stable','ice_stable']:
 a=data[n];check(n+'_returns_reversible',results[n]['reason']=='return' and abs(a[-1,2]+8)<.001 and a[-1,9:11].sum()<1e-8 and a[:,9:11].sum(1).max()>1e-5,[float(a[-1,2]),float(a[-1,9:11].sum()),float(a[:,9:11].sum(1).max())])
# Prescribed reversible z ascent/descent is a separate enthalpy-pressure diagnostic.
q,a=path(295,.008,.98,25.);q2,b=path(295,.008,.98,5.);data['prescribed_path']=a;data['prescribed_fine']=b
check('prescribed_path_reversibility',abs(a[-1,7]-a[0,7])<1e-7 and np.max(abs(a[:,8:11].sum(1)-q))<1e-13,[float(a[-1,7]-a[0,7]),float(a[-1,3]-a[0,3])])
check('prescribed_refinement',abs(a[len(a)//2,7]-b[len(b)//2,7])<.001,[float(a[len(a)//2,7]),float(b[len(b)//2,7])])
check('prescribed_expansion_work_sign',a[len(a)//2,3]<a[0,3] and a[len(a)//2,11]>a[0,11],[float(a[len(a)//2,3]-a[0,3]),float(a[len(a)//2,11]-a[0,11])])
# independent enthalpy/gravity/kinetic work check from centered finite-difference trace.
for n in cases:
 a=data[n+'_fine'];t=a[:,0];j=np.arange(1,len(a)-2); dw=(a[j+1,2]-a[j-1,2])/(t[j+1]-t[j-1]); dH=(a[j+1,3]-a[j-1,3])/(t[j+1]-t[j-1]);
 e1=np.max(abs(dw-a[j,13]));e2=np.max(abs(dH+a[j,11]*G*a[j,6]*a[j,2]));check(n+'_work_rate',e1<.001 and e2<.1,[float(e1),float(e2)])
np.savez_compressed(HERE/'traces.npz',**data)
report={'passed':sum(g['pass'] for g in gates.values()),'total':len(gates),'cases':results,'gates':gates,'source_W125_sha256':sha256((HERE.parent/'w125-moist/moist.py').read_bytes()).hexdigest(),'fields':['t_s','z_m','w_mps','H_J_kg','environment_T_K','p_Pa','environment_density_kg_m3','T_K','qv','ql','qi','alpha_m3_kg','RH','buoyancy_m_s2','H_K_PE_total_J_kg','H_roundoff']}
(HERE/'review.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n'); print(report['passed'],report['total']);print({k:v for k,v in gates.items() if not v['pass']});print(json.dumps(results,indent=2))
