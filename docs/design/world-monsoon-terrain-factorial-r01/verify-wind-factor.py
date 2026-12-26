import numpy as np, json, pathlib, sys, hashlib
from scipy.ndimage import gaussian_filter
b=pathlib.Path(sys.argv[1]);o=pathlib.Path(sys.argv[2]); R=1250.;CH,CW=300,600
lon=(np.arange(CW)+.5)*360/CW-180;lat=np.degrees(np.arcsin(1-2*(np.arange(CH)+.5)/CH));X,Y=np.meshgrid(lon,lat);phi=np.radians(Y);ew=2*R*np.arcsin(np.cos(phi)*np.sin(np.pi/CW));dy=np.abs(np.gradient(np.radians(Y),axis=0))*R
g=lambda x,c,s:np.exp(-.5*((x-c)/s)**2)
def check(old,new,label):
 z=np.load(old);w=np.load(new);L=z['land_fraction'];assert np.array_equal(L,w['land_fraction'])
 tkeys=['temperature','land_temperature','sea_temperature'];assert all(np.array_equal(z[k],w[k]) for k in tkeys)
 errs=[];seasons=[]
 for j,m in enumerate([.13,1.10,.29,-.95]):
  A=gaussian_filter((z['land_temperature'][j]-z['sea_temperature'][j])*L,110/np.sqrt(4*np.pi*R**2/(CH*CW)),mode=('nearest','wrap'))
  ex=(np.roll(A,-1,1)-np.roll(A,1,1))/(2*ew);ny=-np.gradient(A,axis=0)/dy
  norm=np.hypot(ex,ny);dot=(3.3*ex+8.5*ny)*np.sign(m)/(np.hypot(3.3,8.5)*np.maximum(norm,1e-15));gate=np.maximum(0,np.minimum(1,dot))*np.tanh(110*norm/(3/1.3))
  q=m*g(X,85,29)*g(Y,16,19)*(gate-1)
  e=float(np.max(np.abs((w['wind_e'][j]-z['wind_e'][j])-3.3*q)));n=float(np.max(np.abs((w['wind_n'][j]-z['wind_n'][j])-8.5*q)));errs.extend([e,n]);assert max(e,n)<1e-12
  seasons.append({'season':j,'max_wind_e_error':e,'max_wind_n_error':n,'gate_weighted_mean':float(np.sum(np.abs(m*g(X,85,29)*g(Y,16,19))*gate)/np.sum(np.abs(m*g(X,85,29)*g(Y,16,19))))})
 return {'pair':label,'max_delta_error':max(errs),'all_pass':True,'seasons':seasons}
r=[check(b,o/'W'/'climate-candidate.npz','W-L'),check(o/'D'/'climate-candidate.npz',o/'DW'/'climate-candidate.npz','DW-D')]
print(r)
json.dump({'checks':r,'note':'Reconstructs wind increment from same paired temperatures at all 180,000 coarse cells x4 seasons. Does not validate physical meteorology.'},open(sys.argv[3],'w'),indent=2)
