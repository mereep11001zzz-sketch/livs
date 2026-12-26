#!/usr/bin/env python3
"""WORLD64: explicit, provisional parent-material/root-zone candidates. No measured soil or species."""
from pathlib import Path
P=Path(__file__).resolve().parent
base=P.parent/'world-biomes-r01/build-biomes.py'
# Reuse identical source climate, geometry, vegetation response and seasonal bucket.
exec(compile(base.read_text().split('actual,dry,sat,err=soil(capnp)')[0],str(base),'exec'))
prev=np.load(D/'world-biomes-r01/biome-candidate.npz')
ice=np.load(D/'world-c7-ice-r01/c7-ice-candidate.npz')
ice_mask=ice['grounded_thickness_m'].ravel()[ids]>0
old=prev['terrestrial_code'].ravel()[ids]
sl=slope.ravel()[ids];latv=lat[iy];lonv=lon[ix]
# Geographic bands indicate plausible material candidates only. Distances are approximate
# point-to-segment on local equirectangular coordinates; no claim of lithological survey.
features=json.load(open(D/'world-geography-structure-r01/zones.json'))['features']
def distance(points):
    result=np.full(len(ids),np.inf,np.float32)
    for a,b in zip(points[:-1],points[1:]):
        cx=np.cos(np.radians((a[1]+b[1])/2))
        x=((lonv-a[0]+180)%360-180)*cx;y=latv-a[1]
        bx=((b[0]-a[0]+180)%360-180)*cx;by=b[1]-a[1]
        t=np.clip((x*bx+y*by)/(bx*bx+by*by),0,1)
        result=np.minimum(result,np.hypot(x-bx*t,y-by*t)*np.pi*R/180)
    return result
dm={f['id']:distance(f['points']) for f in features if f['id'] in ['G01','G02','G03','G04','G05','G06','G07','G08','G09']}
young=np.minimum.reduce([dm[x] for x in ['G01','G05','G07']])
aged=np.minimum.reduce([dm[x] for x in ['G03','G06','G08','G09']])
# 1 residual mixed, 2 weathered older highland, 3 young mountain debris,
# 4 possible volcanic deposits, 5 fluvial deposition, 6 cold/glacial debris, 7 ice cover
m=np.ones(len(ids),np.uint8)
m[(aged<100)&(hv>100)]=2
m[(young<85)&(hv>300)]=3
m[(dm['G02']<65)&(lonv>110) | ((dm['G04']<45)&(hv>350))]=4
m[(np.abs(latv)>55)&(warm<15)&(hv>50)]=6
m[alluv & (hv<1800)]=5
m[ice_mask]=7
labels=['海','混合風化物','古い高地の風化物','若い山地の岩屑','火山性堆積物候補','河川堆積物候補','寒冷・氷成岩屑候補','氷床（根域なし）']
# Input values are scenario design parameters, not measured properties or fixed by parent rock alone.
# Fraction is fine-earth field-capacity minus wilting-point; depth is root-accessible, not bedrock depth.
depth0=np.array([0,.9,1.1,.55,.85,1.35,.35,0],np.float32)[m]
frac=np.array([0,.12,.14,.09,.14,.16,.10,0],np.float32)[m]
stone0=np.array([0,.18,.18,.42,.25,.08,.4,0],np.float32)[m]
depth=depth0*(.25+.75*np.exp(-sl/.085))*np.clip((warm+4)/14,.30,1)
stone=np.where(m==7,0,np.clip(stone0+.22*(1-np.exp(-sl/.10)),0,.8))
cap=(1000*depth*frac*(1-stone)).astype(np.float32)
assert np.all(cap>=0) and np.all(cap[ice_mask]==0)
# Independent baseline replay to verify exact earlier classification.
a0,d0,_,err0=soil(capnp)
assert np.array_equal(classify(a0,d0),old)
a,d,_,err=soil(cap);new=classify(a,d);new[ice_mask]=11
old_corrected=old.copy();old_corrected[ice_mask]=11
# All C7 corrected ecology codes and water overlays remain from WORLD63, regardless of soil.
c7=ice['c7_mask'].ravel()[ids]
assert np.array_equal(new[ice_mask],np.full(ice_mask.sum(),11))
new[c7]=ice['candidate_ecology_code'].ravel()[ids][c7]
old_corrected[c7]=new[c7]
targets=json.load(open(D/'world-climate-fronts-r01/balanced/calibration-review.json'))['candidate']
rows=[];phi=np.radians(latv);lam=np.radians(lonv)
def stats(code,mask): return {str(i):int(n) for i,n in enumerate(np.bincount(code[mask],minlength=12)) if n}
def trans(from_,to_,mask):
    f=from_[mask];t=to_[mask];n=np.bincount(f.astype(int)*12+t,minlength=144).reshape(12,12)
    return {f'{i}->{j}':int(n[i,j]) for i,j in zip(*np.nonzero(n)) if i!=j}
for t in targets:
    x,y=np.radians(t['lon_lat']);dist=2*R*np.arcsin(np.sqrt(np.clip(np.sin((phi-y)/2)**2+np.cos(phi)*np.cos(y)*np.sin((lam-x)/2)**2,0,1)))
    sel=dist<=t['radius_km']
    rows.append(dict(id=t['id'],cells=int(sel.sum()),base=stats(old_corrected,sel),candidate=stats(new,sel),transitions=trans(old_corrected,new,sel),capacity_mean_mm=float(cap[sel].mean()),water_satisfaction=float(a[sel].mean())))
    if t['id']=='C6-E':site=sel
# Same fixed C6-E climate at identical grid cells. Test only depth OR texture.
def trial(z,f,k=.15):
    kcap=np.float32(z*f*(1-k)*1000)
    st=np.zeros(site.sum(),np.float32);l=liq[:,site];n=need[:,site];g=grow[:,site]
    for year in range(6):
        ratios=[];end=[];res=0.
        for j in range(4):
            avail=st+l[j];up=np.minimum(n[j],avail);rem=avail-up;ex=np.maximum(rem-kcap,0);st=rem-ex
            res=max(res,float(np.max(np.abs(avail-up-ex-st))))
            ratios.append(up/np.maximum(n[j],.001));end.append(st.copy())
    rat=np.stack(ratios);ac=(np.where(g,rat*n,0).sum(0)/np.maximum(gneed[site],.001));dy=(g&(rat<.6)).sum(0)
    # Insert site values in actual full vector so classification uses identical thresholds.
    aa=a0.copy();dd=d0.copy();aa[site]=ac;dd[site]=dy
    code=classify(aa,dd)
    return dict(depth_m=z,fine_earth_available_fraction=f,stone_fraction=k,capacity_mm=float(kcap),cells=int(site.sum()),classes=stats(code,site),mean_satisfaction=float(ac.mean()),seasonal_end_storage_mm=[float(i.mean()) for i in end],seasonal_satisfaction=[float(i.mean()) for i in rat],balance_residual_mm=res),code
cases={};codes={}
for key,z,f in [('shallow',.5,.12),('deep',1,.12),('coarse',1,.07),('fine_loam',1,.16)]:
    cases[key],codes[key]=trial(z,f)
lo=classify(*soil(capnp*.70)[:2]);hi=classify(*soil(capnp*1.30)[:2])
pair={'depth':trans(codes['shallow'],codes['deep'],site),'texture':trans(codes['coarse'],codes['fine_loam'],site),'old_minus30':trans(old,lo,site),'old_plus30':trans(old,hi,site),'old_union_changed':int(((lo!=old)|(hi!=old))[site].sum())}
def full(v,dt):
    u=np.zeros(L.size,dt);u[ids]=v;return u.reshape(L.shape)
assert np.array_equal(L,prev['landmask'])
assert max(err,err0,*[v['balance_residual_mm'] for v in cases.values()])<.001
hsh=lambda v:hashlib.sha256(v.tobytes()).hexdigest()
np.savez_compressed(P/'soil-candidate.npz',landmask=L,material=full(m,np.uint8),root_depth_m=full(depth,np.float32),fine_earth_fraction=full(frac,np.float32),stone_fraction=full(stone,np.float32),capacity_mm=full(cap,np.float32),vegetation_potential=full(new,np.uint8),previous_corrected=full(old_corrected,np.uint8),water_overlay=prev['water_habitat_overlay'])
report=dict(status='provisional material and rooting-water scenario; no measured geology, soil, species or forest cover',materials=[dict(code=i,name=labels[i],area_km2=float((m==i).sum()*A),mean_capacity_mm=float(cap[m==i].mean()) if (m==i).any() else 0) for i in range(1,8)],capacity_range_mm=[float(cap.min()),float(cap.max())],outside_c7_changed=int((new!=old_corrected).sum()),region_rows=rows,c6_e_cases=cases,c6_e_transitions=pair,water_residual_mm=max(err,err0),source_hashes=dict(terrain=hsh(h),land=hsh(L),precip=hsh(rain),temperature=hsh(T),water_overlay=hsh(prev['water_habitat_overlay'])),candidate_hashes=dict(material=hsh(full(m,np.uint8)),capacity=hsh(full(cap,np.float32)),vegetation=hsh(full(new,np.uint8))),validation=dict(baseline_replayed_exact=True,land_preserved=True,ice_zero_root_capacity=True,c7_ecology_preserved=True,water_overlay_preserved=True))
(P/'soil-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ['capacity_range_mm','outside_c7_changed','c6_e_cases','c6_e_transitions','validation']},ensure_ascii=False,indent=2))
