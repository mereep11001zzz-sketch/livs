"""Independent synthetic interface probes; no climate outcomes used for setup."""
import sys,pathlib,json,numpy as np
sys.path.insert(0,sys.argv[1]);from local_model import build_local_fields
out=pathlib.Path(sys.argv[2]);c={}
def ck(k,v):c[k]=bool(v);assert c[k],k
# Native 12x20, blocks 3x5 (4x4 coarse), synthetic continuous strip.
land=np.ones((12,20),bool);land[:,:5]=False;land[:,15:]=False
height=np.zeros_like(land,dtype='i2');height[:,8:11]=800;height[:,11:13]=300
agg=lambda x:x.reshape(4,3,4,5).mean((1,3))
L=agg(land);O=1-L;h=agg(np.where(land,height,0))/np.maximum(L,1e-12)
Tland=np.full((4,4),30.);Tsea=np.full((4,4),20.);U=np.full((4,4),5.);V=np.zeros((4,4))
a=build_local_fields(height,land,L,O,h,Tland,Tsea,U,V,1250.)
b=build_local_fields(height,land,L,O,h,Tland,Tsea,-U,V,1250.)
z=build_local_fields(height,land,L,O,h,Tland,Tsea,V,V,1250.)
# shape, bounded and no inland creation. Coarse toy world has long distances; use smaller radius at 12km effective fetch.
for k,r in [('east',a),('west',b),('calm',z)]:
 ck(k+'_keys',list(r)==['lift','lee','cooling']);ck(k+'_shape',all(v.shape==L.shape for v in r.values()));ck(k+'_finite',all(np.isfinite(v).all() for v in r.values()));ck(k+'_bounds',np.all((r['lift']>=0)&(r['lift']<=.13)) and np.all((r['lee']>=0)&(r['lee']<=.13)) and np.all((r['cooling']<=0)&(r['cooling']>=-4)));ck(k+'_no_ocean_effect',all(np.all(v[L==0]==0) for v in r.values()))
ck('calm_no_changes',all(np.all(v==0) for v in z.values()))
ck('reverse_changes_lift_lee',not(np.array_equal(a['lift'],b['lift']) and np.array_equal(a['lee'],b['lee'])))
# Same geometry and actual marine fetch at shorter toy radius, warmer sea must never cool land.
r=20.;a=build_local_fields(height,land,L,O,h,Tland,Tsea,U,V,r);b=build_local_fields(height,land,L,O,h,Tland,Tsea,-U,V,r)
ck('cooling_from_upwind_sea_eastward',a['cooling'][:,1].mean()<a['cooling'][:,2].mean())
ck('cooling_from_upwind_sea_westward',b['cooling'][:,2].mean()<b['cooling'][:,1].mean())
warm=build_local_fields(height,land,L,O,h,Tland,np.full((4,4),40.),U,V,r);ck('warm_sea_not_cooling',np.all(warm['cooling']==0))
# Rotate half of toy longitude ring so land/ocean fetch crosses seam.
# Native/physical rotation of a multiple of 5 columns keeps coarse block ordering.
for roll in [5,10,15]:
 zz=np.roll(height,roll,axis=1);ll=np.roll(land,roll,axis=1);l0=agg(ll);o0=1-l0;h0=agg(np.where(ll,zz,0))/np.maximum(l0,1e-12)
 for sign,ref in [(1,a),(-1,b)]:
  rr=build_local_fields(zz,ll,l0,o0,h0,Tland,Tsea,U*sign,V,r)
  ck(f'longitude_periodic_shift_{roll}_sign_{sign}',all(np.allclose(rr[k],np.roll(ref[k],roll//5,axis=1),rtol=0,atol=1e-12) for k in ref))
json.dump({'checks':c,'count':len(c),'all_pass':True,'note':'Synthetic 12x20 test uses toy sphere radius20 for fetch illustration; not weather measured.'},open(out/'local-independent-checks.json','w'),indent=2);print(c)
