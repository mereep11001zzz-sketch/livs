from pathlib import Path
import numpy as np,json,hashlib
from run import geometry
import dynamics_pv as pv
P=Path(__file__).parent
m=geometry(3,1250000);M=pv.Model(m,40/1250000)
h,u,b,_=M.exact(0,'moving');h0=h.copy();u0=u.copy();I0=M.invariants(h,u,b)
end=.2/M.omega;dt0=pv.cfg['cfl']*np.min(m['D'])/(np.sqrt(pv.g*h.max())+np.max(np.linalg.norm(u,axis=1)));steps=int(np.ceil(end/dt0));dt=end/steps
for _ in range(steps):h,u=M.step(h,u,b,dt,None)
q=(M.vert(u)+M.f)/h
# Fixed numerical comparator not meteorological state. No qualified F06.
np.savez_compressed(P/'candidate-state.npz',cell_index=np.arange(len(h)),center_unit=m['p'],area_m2=m['A'],edge_a=m['a'],edge_b=m['b'],edge_length_m=m['L'],depth_m=h,tangent_velocity_cartesian_m_s=u,bottom_m=b,pv_m_inv_s_inv=q,initial_depth_m=h0,initial_tangent_velocity_cartesian_m_s=u0)
data=P/'candidate-state.npz'
o={'schema':'LIVS-R05-Q01-SHALLOW-WATER-CANDIDATE/1','input_id':'R05-A-CANDIDATE-MOVING-642','qualification':'DIAGNOSTIC_ONLY','allow_as_F06':False,'actual_weather':False,'actual_supply':False,'production_authorization':False,'source':'R04 fixed geometry, R05 PV-constrained comparator','radius_m':1250000,'cells':len(h),'edges':len(m['a']),'frame':'right-handed Cartesian sphere (unit centers), velocity tangent to cell-center sphere','case':'moving analytic solid-body tilted axis','world_s':end,'steps':steps,'dt_world_s':dt,'state_file':data.name,'state_sha256':hashlib.sha256(data.read_bytes()).hexdigest(),'discrete_pv_unit':'1/(m*s)','depth_is_atmospheric_pressure':False,'mass_is_depth_area_not_kg':True,'requirements_before_weather':['local conservative transport with scalable stencil','long-time height+velocity+PV accuracy','wet compressible thermal atmosphere, ocean/surface exchange, enthalpy','physically sourced mass/density/pressure/rainfall','time/units and grid matched authoritative F06 contract']}
(P/'IMPLEMENTATION-INPUT.json').write_text(json.dumps(o,indent=2)+'\n')
