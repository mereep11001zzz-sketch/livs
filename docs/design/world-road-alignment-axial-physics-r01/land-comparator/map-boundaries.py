import numpy as np, pathlib, hashlib, json
P=pathlib.Path(__file__).parent; S=P.parent/'w119-terrain/work'
z=np.fromfile(S/'K.bin','<i2').reshape(1500,3000)
L=np.fromfile(S/'land.bin','u1').reshape(z.shape)
assert L.sum()==1664541 and np.all(z[L==1]>0)
sha=lambda x:hashlib.sha256(x.tobytes()).hexdigest()
assert sha(z)=='19752a85946002018a7da0224ca86be51d122837d416bf37c158924117e1fdad'
# Latitude band edges in sin(latitude) chosen by cumulative Gaussian quadrature weights:
# exact integration mass per model row. Longitude center 0 (wrapped across Greenwich).
nodes,w=np.polynomial.legendre.leggauss(32); nodes,w=nodes[::-1],w[::-1]
sedge=1-2*np.arange(1501)/1500; tedge=1-np.r_[0,np.cumsum(w)]
A=np.maximum(0,np.minimum(tedge[:-1,None],sedge[None,:-1])-np.maximum(tedge[1:,None],sedge[None,1:]))
x=-180+np.arange(3001)*.12
lons=np.arange(64)*360/64; width=360/64
B=np.zeros((64,3000))
for k in [-360,0,360]:
    B+=np.maximum(0,np.minimum(lons[:,None]+width/2,x[None,1:]+k)-np.maximum(lons[:,None]-width/2,x[None,:-1]+k))
assert np.max(abs(A.sum(1)-w))<1e-14 and np.max(abs(B.sum(1)-width))<1e-12
assert np.max(abs(A.sum(0)-2/1500))<1e-14 and np.max(abs(B.sum(0)-.12))<1e-12
weights=w[:,None]*np.ones((1,64))/128
fraction=(A@L@B.T)/(w[:,None]*width)
integrated=(A@np.where(L,z,0)@B.T)/(w[:,None]*width)
landmean=np.divide(integrated,fraction,out=np.zeros_like(fraction),where=fraction>1e-12)
assert abs((fraction*weights).sum()-L.mean())<1e-13
assert abs((integrated*weights).sum()-np.where(L,z,0).mean())<1e-10
# ExoPlaSim surface code uses >.5 in some land processes and fractional flux weighting elsewhere.
# A single disjoint binary tile is the more interpretable smoke input; keep fractions for mapping audit.
binary=(fraction>.5).astype(float); height=binary*landmean
def sra(code,a,fmt):
    path=P/f'N032_surf_{code:04}.sra'
    with path.open('w') as f:
        f.write(''.join(f'{x:10d}' for x in [code,0,20090101,0,64,32,0,0])+'\n')
        np.savetxt(f,a.reshape(-1,8),fmt=fmt,delimiter=' ')
    assert np.max(abs(np.loadtxt(path,skiprows=1).reshape(a.shape)-a))<0.00051
sra(172,binary,'%10.6f'); sra(129,9.80665*height,'%10.3f')
np.savez_compressed(P/'T21-remap.npz',latitude=np.degrees(np.arcsin(nodes)),longitude=lons,sinlat_edges=tedge,weights=weights,land_fraction=fraction,land_area_mean_height=landmean,whole_cell_mean_height=integrated,binary_land=binary,smoke_height=height)
j={'status':'conservative remap; binary smoke approximation','K4_SHA256':sha(z),'land_SHA256':sha(L),'source_grid':[1500,3000],'model_grid':[32,64],'native_land_fraction':float(L.mean()),'exact_remap_land_fraction':float((weights*fraction).sum()),'binary_land_fraction':float((weights*binary).sum()),'binary_land_cells':int(binary.sum()),'partial_cells':int(((fraction>1e-8)&(fraction<1-1e-8)).sum()),'native_max_land_height_m':int(z[L==1].max()),'model_max_land_height_m':float(height.max()),'native_area_mean_elevation_m':float(np.where(L,z,0).mean()),'exact_remap_area_mean_elevation_m':float((weights*integrated).sum()),'binary_area_mean_elevation_m':float((weights*height).sum()),'area_class_mismatch_fraction':float((weights*np.where(binary>0,1-fraction,fraction)).sum()),'equatorial_longitude_width_km':1250*2*np.pi/64,'surface_files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in P.glob('*.sra')}}
(P/'mapping-review.json').write_text(json.dumps(j,indent=2))
print(json.dumps(j,indent=2))
