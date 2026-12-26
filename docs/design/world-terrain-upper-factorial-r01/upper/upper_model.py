"""W115 candidate, frozen before evaluating precipitation. Effective-layer wind proxy, not a pressure-level solver."""
import numpy as np
from scipy import ndimage
from scipy.interpolate import interp1d
from pathlib import Path
import json
R_EARTH=6371000.; G=9.80665; OMEGA=7.2921159e-5
COEFF_PATH=Path(__file__).with_name('upper-fit.json')
def features(X,Y,L,h,T,u,v,ug,vg):
    # Low tropospheric angular-scale temperature gradient proxy; sea-level adjustment
    # removes resolved 6K/km temperature drop already in D. No rain/territory field.
    z=T+6*h*L/1000.
    regular_lat=np.linspace(89.7,-89.7,z.shape[0])
    interpolation=interp1d(Y[:,0],z,axis=0,bounds_error=False,fill_value=(z[-1],z[0]),assume_sorted=False)
    reg=interpolation(regular_lat)
    sig=5/.6
    reg=ndimage.gaussian_filter(reg,(sig,sig),mode=('nearest','wrap'))
    zp=interp1d(regular_lat,reg,axis=0,bounds_error=False,fill_value=(reg[-1],reg[0]),assume_sorted=False)(Y[:,0])
    lat=np.radians(Y); dlon=np.radians(X[0,1]-X[0,0])
    cos=np.cos(lat)
    # Earth angular normalization is deliberate: no claim that the compact world has Earth's metric scale.
    dy=np.gradient(zp,np.radians(Y[:,0]),axis=0)/R_EARTH
    dx=(np.roll(zp,-1,axis=1)-np.roll(zp,1,axis=1))/(2*dlon*R_EARTH*np.maximum(cos,.1))
    dx*=np.clip(cos/.1,0,1)
    f_inv=np.sin(lat)/(np.sin(lat)**2+np.sin(np.radians(15))**2)/(2*OMEGA)
    tK=np.clip(zp+273.15,200,330)
    # Thermal-wind vertical shear for 1km effective displacement; broad surface proxy, not real upper temp field.
    a=-1000*G*f_inv*dy/tK; b=1000*G*f_inv*dx/tK
    speed=np.hypot(a,b); scl=np.minimum(1,8/np.maximum(speed,1e-12));a*=scl;b*=scl
    return ug-u,vg-v,a,b
def build_upper(season,X,Y,L,h,tland,tsea,T,u,v,u_upper,v_upper):
    fit=json.loads(COEFF_PATH.read_text());alpha,beta=fit['coefficients_alpha_beta']
    du,dv,tu,tv=features(X,Y,L,h,T,u,v,u_upper,v_upper)
    a=u+alpha*du+beta*tu;b=v+alpha*dv+beta*tv
    assert a.shape==b.shape==u.shape and np.isfinite(a).all() and np.isfinite(b).all()
    return {'u_upper':a,'v_upper':b,'diagnostic':{'alpha':alpha,'beta':beta,'max_effective_shear':float(np.hypot(a-u,b-v).max()),'scope':'1km effective shear proxy, no pressure-level identification or cap change'}}
