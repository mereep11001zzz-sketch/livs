"""Conservative pairwise air/ocean/ice stress fixture, not yet in global R03.
Linear drag exact pair substep; dissipated relative kinetic energy returned to heat.
Masses and coefficients are hypothetical representative columns, not calibrated.
"""
import numpy as np,json
mass=np.array([8000.,25625.,917.])
coef=[(0,1,.025),(0,2,.012),(1,2,.120)]
def energy(v):return float(np.sum(.5*mass[:,None]*v*v))
def momentum(v):return np.sum(mass[:,None]*v,axis=0)
def pair(v,i,j,k,dt):
    mi,mj=mass[i],mass[j];a=v[i].copy();b=v[j].copy();rel=a-b
    decay=np.exp(-k*(1/mi+1/mj)*dt);impulse=(mi*mj/(mi+mj))*(1-decay)*rel
    before=energy(v);v[i]-=impulse/mi;v[j]+=impulse/mj
    return before-energy(v)
def run(dt,init):
    v=np.array(init,dtype=float);initial_m=momentum(v);initial_e=energy(v);heat=0.;max_p=max_e=0.
    for _ in range(round(86400/dt)):
        for i,j,k in coef[:2]:heat+=pair(v,i,j,k,dt/2)
        i,j,k=coef[2];heat+=pair(v,i,j,k,dt)
        for i,j,k in reversed(coef[:2]):heat+=pair(v,i,j,k,dt/2)
        max_p=max(max_p,float(np.max(abs(momentum(v)-initial_m))));max_e=max(max_e,abs(energy(v)+heat-initial_e))
    return {'dt_seconds':dt,'initial_momentum':initial_m.tolist(),'ending_velocity':v.tolist(),'heat_J_m2':heat,'max_momentum_error_kg_m_s':max_p,'max_total_energy_error_J_m2':max_e}
if __name__=='__main__':
    initial=[[10,3],[.4,-.1],[1,0]]
    a=run(600,initial);b=run(300,initial);c=run(150,initial);rest=run(600,[[1,1]]*3)
    r={'cases':[a,b,c,rest],'maximum_speed_difference_dt_half':float(np.max(abs(np.array(a['ending_velocity'])-b['ending_velocity']))),'maximum_speed_difference_dt_quarter':float(np.max(abs(np.array(b['ending_velocity'])-c['ending_velocity']))),'momentum_energy_conserved':all(x['max_momentum_error_kg_m_s']<1e-6 and x['max_total_energy_error_J_m2']<1e-5 for x in [a,b,c,rest]),'rest_exact':rest['heat_J_m2']==0 and rest['ending_velocity']==[[1.,1.]]*3,'scope':'idealized linear pair exchange; no nonlinear drag calibration, ice rheology, or global implementation'}
    print(json.dumps(r,indent=2));open('stress-exchange-fixture.json','w').write(json.dumps(r,indent=2)+'\n')
