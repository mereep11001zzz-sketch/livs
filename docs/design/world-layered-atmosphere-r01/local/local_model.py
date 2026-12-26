#!/usr/bin/env python3
"""WORLD112 local relief exchange and maritime thermal correction, geometry only.

No country/region masks, rainfall targets, extra moisture or direct precipitation multipliers.
Arrays: native heights (m), land mask, coarse area fractions, mean land height (m),
land/sea thermal state (C), east/north winds (m/s), world sphere radius (km).
Returns same coarse grid, lift/lee per-step interlayer exchange fractions and cooling C.
"""
import numpy as np
from scipy import ndimage as ndi

# Frozen design values, derived from existing W109 condensation scale, not fitted to rain.
RELIEF_DENOM = 18000.0       # W109 uplift denominator, shared scale for exchange proxy
EXCHANGE_CAP = .13            # W109 orographic loss cap; caller caps total exchange <= .24
LOWLAND_CEILING_M = 400.0     # maritime shallow-layer exposure proxy, not observed inversion
FETCH_DECAY_KM = 12.0         # order one W109 coarse block
FETCH_LIMIT_KM = 30.0        # finite support; no global nearest ocean cooling
WIND_FULL_M_S = 5.0          # saturating exposure proxy
THERMAL_COUPLING = .35       # bounded coupling to upwind sea-air contrast
COOLING_CAP_C = 4.0          # cap on land-air correction, not a target temperature

_CACHE = None

def _ocean_from_land(land, coarse_o, fy, fx):
    """Use exact connected open ocean; verify coarse fractions, not lake as marine water."""
    if not np.any(coarse_o):
        return np.zeros_like(land)
    labels,n=ndi.label(~land)
    p=np.arange(n+1,dtype=np.int32)
    def root(x):
        while p[x]!=x:p[x]=p[p[x]];x=p[x]
        return x
    for a,b in zip(labels[:,0],labels[:,-1]):
        if a and b:p[root(a)]=root(b)
    labels=np.array([root(i) for i in range(n+1)],np.int32)[labels]
    counts=np.bincount(labels.ravel());counts[0]=0
    ocean=labels==np.argmax(counts)
    ch,cw=coarse_o.shape
    actual=ocean.reshape(ch,fy,cw,fx).mean((1,3))
    if not np.allclose(actual,coarse_o,atol=1e-12,rtol=0):
        raise ValueError("native connected ocean differs from provided coarse O; cannot infer marine fetch safely")
    return ocean

def _last_event(event, axis, reverse, periodic):
    """Last ocean/blocking event along upwind axis; no periodic wrap in latitude."""
    e=np.flip(event,axis=axis) if reverse else event
    n=e.shape[axis];sh=[1,1];sh[axis]=n
    ix=np.arange(n,dtype=np.int32).reshape(sh)
    marks=np.where(e,ix,-1)
    hist=np.maximum.accumulate(marks,axis=axis)
    if periodic:
        last=hist[:,-1:]
        hist=np.where((hist<0)&(last>=0),last,hist)
    if reverse:
        hist=np.where(hist>=0,n-1-hist,-1)
        hist=np.flip(hist,axis=axis)
    return hist

def _geometry(native_height,native_land,coarse_L,coarse_O,h,R):
    global _CACHE
    # Caller reuses frozen native arrays each season; cache by object identity with strong references.
    # If independently new arrays, recalculate. Inputs must not be mutated during reuse.
    if _CACHE is not None and _CACHE['height_obj'] is native_height and _CACHE['land_obj'] is native_land and _CACHE['R']==R and np.array_equal(_CACHE['coarse_L'],coarse_L) and np.array_equal(_CACHE['coarse_O'],coarse_O):
        return _CACHE
    land=np.asarray(native_land,dtype=bool);z=np.asarray(native_height);H,W=land.shape;ch,cw=coarse_L.shape
    if z.shape!=land.shape or H%ch or W%cw:raise ValueError("incompatible native/coarse shape")
    fy,fx=H//ch,W//cw
    if not np.allclose(land.reshape(ch,fy,cw,fx).mean((1,3)),coarse_L,atol=1e-12,rtol=0):
        raise ValueError("native land coverage mismatch")
    if not np.allclose(np.where(land,z,0).reshape(ch,fy,cw,fx).mean((1,3))/np.maximum(coarse_L,1e-12),h,atol=1e-9,rtol=0):
        raise ValueError("coarse mean native land height mismatch")
    ocean=_ocean_from_land(land,coarse_O,fy,fx)
    yi,xi=np.where(land);ci=(yi//fy*cw+xi//fx).astype(np.int32)
    center=z[yi,xi].astype(np.float64)
    # Surface height on open sea = 0; don't use bathymetry or -32768 unknown water.
    # Other unknown-water cells are excluded from relief difference, not assigned a fictitious water level.
    # Upwind deltas for (u>0 from west; u<0 from east; v>0 from south; v<0 from north).
    directions=[(0,-1),(0,1),(1,0),(-1,0)]
    diffs=[]
    for dy,dx in directions:
        ny=np.clip(yi+dy,0,H-1);nx=(xi+dx)%W
        valid=(yi+dy>=0)&(yi+dy<H)
        zh=np.where(land[ny,nx],z[ny,nx],np.where(ocean[ny,nx],0,center))
        diffs.append((center-zh)*valid*(fy if dy else fx))
    # Find first ocean or highland/unknown-water barrier along each upwind native cardinal ray.
    # Event scan is periodic only along longitude, with exact great-circle center distance.
    # Air behind a >=400m barrier gets no shallow marine coupling in this proxy.
    event=ocean|(land&(z>=LOWLAND_CEILING_M))|(~land&~ocean)
    lat=np.arcsin(1-2*(np.arange(H)+.5)/H)
    fetch=[]
    for dy,dx in directions:
        axis=1 if dx else 0
        reverse=bool(dx>0 or dy>0)
        hist=_last_event(event,axis,reverse,periodic=bool(dx))
        mark=hist[yi,xi];ok=mark>=0
        sy=np.where(ok,mark,yi) if dy else yi
        sx=np.where(ok,mark,xi) if dx else xi
        ok &= ocean[sy,sx]
        if dx:
            dis=(sx-xi)%W if dx>0 else (xi-sx)%W
            # Directed along-latitude travel, never the shorter arc against wind.
            distance=2*np.pi*R*np.cos(lat[yi])*dis/W
        else:distance=R*np.abs(lat[yi]-lat[sy])
        ok &= distance<=FETCH_LIMIT_KM
        factor=np.where(ok,np.exp(-distance/FETCH_DECAY_KM),0.)
        fetch.append(((sy//fy*cw+sx//fx).astype(np.int32),factor))
    _CACHE={'height_obj':native_height,'land_obj':native_land,'R':R,'coarse_L':np.array(coarse_L,copy=True),'coarse_O':np.array(coarse_O,copy=True),'ci':ci,'center':center,'diffs':diffs,'fetch':fetch,'block_shape':(fy,fx)}
    return _CACHE

def build_local_fields(native_height,native_land,coarse_L,coarse_O,h,tland,tsea,u,v,R):
    coarse_L=np.asarray(coarse_L);coarse_O=np.asarray(coarse_O)
    h=np.asarray(h);tland=np.asarray(tland);tsea=np.asarray(tsea);u=np.asarray(u);v=np.asarray(v)
    for a in [coarse_O,h,tland,tsea,u,v]:
        if a.shape!=coarse_L.shape or not np.all(np.isfinite(a)):raise ValueError("nonfinite or mismatched coarse input")
    if np.any(coarse_L<0) or np.any(coarse_O<0) or np.any(coarse_L+coarse_O>1+1e-12):raise ValueError("invalid land/sea fractions")
    g=_geometry(native_height,native_land,coarse_L,coarse_O,h,R)
    ci=g['ci'];fy,fx=g['block_shape'];n=coarse_L.size;shape=coarse_L.shape
    U=u.ravel()[ci];V=v.ravel()[ci];we=np.maximum(U,0);ww=np.maximum(-U,0);wn=np.maximum(V,0);ws=np.maximum(-V,0);weights=[we,ww,wn,ws]
    up=np.zeros(ci.size);down=np.zeros(ci.size)
    for diff,weight in zip(g['diffs'],weights):
        up+=np.maximum(diff,0)*weight
        down+=np.maximum(-diff,0)*weight
    # Area-average fine unresolved upslope/downslope in the same W109 Δh coarse-step units.
    uf=np.bincount(ci,weights=up,minlength=n).reshape(shape)/(fy*fx)
    df=np.bincount(ci,weights=down,minlength=n).reshape(shape)/(fy*fx)
    wz=np.where(u>=0,np.roll(h,1,1),np.roll(h,-1,1))
    nz=np.vstack([h[:1],h[:-1]]);sz=np.vstack([h[1:],h[-1:]])
    vz=np.where(v>=0,sz,nz)
    uc=(np.maximum(h-wz,0)*np.abs(u)+np.maximum(h-vz,0)*np.abs(v))*coarse_L
    dc=(np.maximum(wz-h,0)*np.abs(u)+np.maximum(vz-h,0)*np.abs(v))*coarse_L
    # Subtract resolved coarse uplift/descent before clipping; no repeated large-scale slope.
    lift=np.clip((uf-uc)/RELIEF_DENOM,0,EXCHANGE_CAP)
    lee=np.clip((df-dc)/RELIEF_DENOM,0,EXCHANGE_CAP)
    # Cooling is a bounded land-air thermal response to cooler **upwind actual sea**, not to elevation itself.
    # Directional four-ray mixture by |u|+|v|, wind speed exposure saturates, lowlands only.
    norm=np.maximum(np.abs(U)+np.abs(V),1e-12);wind=np.minimum(np.hypot(U,V)/WIND_FULL_M_S,1.)
    low=np.square(1-np.clip(g['center']/LOWLAND_CEILING_M,0,1))
    t0=tland.ravel()[ci];corr=np.zeros(ci.size)
    for (source,exposure),weight in zip(g['fetch'],weights):
        contrast=np.maximum(t0-tsea.ravel()[source],0.)
        corr+=weight/norm*exposure*np.minimum(THERMAL_COUPLING*contrast,COOLING_CAP_C)
    native_cool=-corr*wind*low
    # Caller applies to tland (land-only state), so normalize over native land count, not entire block;
    # mixed mean T subsequently multiplies by coarse land fraction.
    cooling=np.bincount(ci,weights=native_cool,minlength=n).reshape(shape)/np.maximum(coarse_L*fy*fx,1)
    for a in [lift,lee,cooling]:
        a[coarse_L==0]=0
        assert np.all(np.isfinite(a))
    assert np.all((lift>=0)&(lift<=EXCHANGE_CAP)) and np.all((lee>=0)&(lee<=EXCHANGE_CAP))
    assert np.all((cooling<=1e-12)&(cooling>=-COOLING_CAP_C-1e-12))
    return {'lift':lift,'lee':lee,'cooling':cooling}
