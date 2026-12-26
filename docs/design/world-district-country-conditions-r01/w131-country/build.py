"""WORLD131 design screening only. Run from scratch root: python w131-country/build.py.
Read immutable W130 publication files and recovered W120 terrain; no production or adoption."""
import numpy as np, csv, json, hashlib, pathlib, subprocess, gzip, io
from scipy.ndimage import label
P=pathlib.Path(__file__).resolve().parent; R=P.parent; base='ee9915224f9f28dfdd195f54ce4dc89c84675bfe'; git=R/'livs-geo-cache'
read=lambda p:list(csv.DictReader(open(p,encoding='utf-8-sig')))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
blob=lambda p:hashlib.sha1(b'blob '+str(p.stat().st_size).encode()+b'\0'+p.read_bytes()).hexdigest()
def check_src(p,repo):
    expected=subprocess.check_output(['git','-C',str(git),'rev-parse',base+':'+repo],text=True).strip()
    assert blob(p)==expected,(p,blob(p),expected)
    return {'local':str(p.relative_to(R)),'repo':repo,'blob':expected,'sha256':sha(p)}
src=[]
for local,repo in [
 ('w130-country/country-177.csv','world-production-inputs-r01/w130-country/country-177.csv'),
 ('w130-country/supply-sensitivity.csv','world-production-inputs-r01/w130-country/supply-sensitivity.csv'),
 ('w130-urban/hub-crosswalk.csv','world-production-inputs-r01/w130-urban/hub-crosswalk.csv'),
 ('w121-recovered/ecology-source/territorial-allocation-candidate.npz','world-177-natural-review-r01/ledger/territorial-allocation-candidate.npz'),
 ('w131-country/source/water.json','world-177-natural-review-r01/hydro/five-country-water-review.json'),
 ('w131-country/source/climate.npz','world-177-natural-review-r01/climate/climate-ecology-sensitivity.npz'),
 ('w131-country/source/climate-review.json','world-177-natural-review-r01/climate/review.json'),
 ('w131-country/source/transport.json','world-177-natural-review-r01/transport/relief-and-network.json')]:
    src.append(check_src(R/local,'docs/design/'+repo))
country=read(R/'w130-country/country-177.csv'); hubs=read(R/'w130-urban/hub-crosswalk.csv')
supply={x['country_id']:x for x in read(R/'w130-country/supply-sensitivity.csv') if x['reserve_pct_W107']=='100'}
water=json.loads((P/'source/water.json').read_text())['records']
a=np.load(R/'w121-recovered/ecology-source/territorial-allocation-candidate.npz')['territorial_index_candidate']; H,W=a.shape; A=4*np.pi*1250**2/(H*W)
B=R/'w121-recovered/terrain-base'
fields={'C-z':('i2','07ee75d757f5f386d23890a1143648361294729d62feed8a954a9cd6365c8fb4'),'Hstrict-z':('i2','64e08bc5b05b51e262c385ea3af12655a89b7a9f75535d4640cfc85a810bbf0b'),'Hstrict-acc':('i4','0b4d72c238607280254ceb4d96c21323c6beb98ce7d5f53e0d5a9a51ea2cbde0'),'Hstrict-land':('u1','f20a768d0e5eef894f078fe83c87062798f8afa6e2dfda9ff6ac1ce5ca0bad7e'),'Hstrict-sea':('u1','86244ce9bb496b2fb5339364981a02cfa394588e92c3ff557b855ff874eefdc4')}
arr={}
for k,(dt,expected) in fields.items():
    f=B/(k+'.bin'); assert sha(f)==expected; arr[k]=np.fromfile(f,dtype=dt).reshape(H,W);src.append({'local':str(f.relative_to(R)),'sha256':expected,'provenance':'W121 recovered W120 Hstrict and W108 C; raw replay hashes; reconstructed not a Git blob'})
land=arr['Hstrict-land'].astype(bool); sea=arr['Hstrict-sea'].astype(bool); z=arr['Hstrict-z']; zc=arr['C-z']; acc=arr['Hstrict-acc']
lat=np.arcsin(1-2*(np.arange(H)+.5)/H); dx=2*1250*np.arcsin(np.cos(lat)*np.sin(np.pi/W));dy=1250*np.abs(np.diff(lat))
def grades(z):
    z=z.astype('f4'); g=np.zeros(z.shape,'f4'); nn=np.zeros(z.shape,'u1')
    for iy,ix in [(1,0),(-1,0),(0,1),(0,-1)]:
        zl=np.roll(z,(-iy,-ix),(0,1)); m=np.roll(land,(-iy,-ix),(0,1))
        if iy>0:m[-1]=False
        if iy<0:m[0]=False
        dist=dx if ix else (np.r_[dy,dy[-1]] if iy>0 else np.r_[dy[0],dy])
        g=np.maximum(g,np.where(m,abs(z-zl)/dist[:,None]/10,0));nn+=m
    return g,nn
g,nn=grades(z); gc,_=grades(zc)
coast=land & (np.roll(sea,1,1)|np.roll(sea,-1,1)|np.roll(sea,1,0)|np.roll(sea,-1,0))
def integer_allocate(total,weight,cap):
    # deterministic bounded Hamilton redistribution, no double-spend; exact unless sum cap < total
    cap=np.asarray(cap,dtype='i8');weight=np.asarray(weight,dtype=float)
    assert total>=0 and np.all(cap>=0) and np.all(weight>=0)
    out=np.zeros(len(cap),'i8'); target=min(int(total),int(cap[weight>0].sum()))
    while out.sum()<target:
        remain=target-int(out.sum()); active=(out<cap)&(weight>0); w=np.where(active,weight,0); ideal=remain*w/w.sum(); d=np.minimum((cap-out),np.floor(ideal).astype('i8'));out+=d
        rem=target-int(out.sum()); ix=np.lexsort((np.arange(len(cap)),-(ideal-np.floor(ideal))))
        ix=ix[(out[ix]<cap[ix])&(w[ix]>0)][:rem];out[ix]+=1
    assert out.sum()==target and np.all(out<=cap)
    return out
def verify_id(code,expected):
    if code not in ids or ids[code]!=expected:raise ValueError('wrong or detached namespace code')
ids={int(x['stable_grid_index']):x['country_id'] for x in country}
assert len(ids)==177 and set(ids)==set(range(1,173))|set(range(175,180))
det=(a>179); assert det.sum()==697
assert not set(np.unique(a[det]))&set(ids)
cl=np.load(P/'source/climate.npz'); clidx={int(y)*W+int(x):i for i,(y,x) in enumerate(zip(cl['rows'],cl['cols']))}
checks=[]
def ck(name,x): assert x,name;checks.append(name)
rows=[]; alloc=[]; scen=[]; newcl=[]
for c in country:
    cid=c['country_id']; code=int(c['stable_grid_index']);verify_id(code,cid)
    m=a==code; yy,xx=np.nonzero(m); ck(cid+' declared cell count',len(yy)==int(c['w108_land_cells_candidate']))
    ck(cid+' physical land',np.all(land[m]))
    v=z[m];cc=zc[m];sl=g[m];slc=gc[m];n=nn[m]
    use=(n>0)&(v>0)&(sl<=6); usec=(n>0)&(cc>0)&(slc<=6)
    u=int(c['migration_candidate_urban']);r=int(c['migration_candidate_rural'])
    sqkm=use.sum()*A;need=(u*120+r*250)/1e6
    su=supply[cid]; nh=[h for h in hubs if h['country_id']==cid]
    w108=water.get(c['reference_codes'],{})
    row=dict(country_id=cid,stable_grid_index=code,real_model=c['real_model_names_en'],livs_name=c['name_ja_candidate'],
       W101_old_candidate=c['W101_people_candidate'],W105_legacy_population=c['legacy_grid_total'],
       migration_candidate_total=u+r,migration_candidate_urban=u,migration_candidate_rural=r,actual_population='',actual_capacity='',
       total_design_land_cells=len(yy),design_land_km2=round(len(yy)*A,4),C_screen6_cells=int(usec.sum()),Hstrict_screen6_cells=int(use.sum()),
       Hstrict_screen2_cells=int(((n>0)&(v>0)&(sl<=2)).sum()),Hstrict_screen12_cells=int(((n>0)&(v>0)&(sl<=12)).sum()),
       screened_land_km2=round(sqkm,4),Hstrict_median_height_m=float(np.median(v)),Hstrict_p95_height_m=round(float(np.percentile(v,95)),2),
       Hstrict_coastal_cells=int(coast[m].sum()),Hstrict_acc100_cells=int((acc[m]>=100).sum()),
       footprint_proxy_km2=round(need,4),footprint_proxy_fraction_pct=round(100*need/sqkm,4) if sqkm else '',
       water_L_14d=su['water_L_14d'],power_Wh_14d=su['electricity_Wh_14d'],meals_14d=su['meals_14d'],rides_14d=su['rides_14d'],
       W108_hydrology_outlet_association_count=w108.get('distinct_sea_terminal_outlets',''),W130_candidate_hubs=len(nh),actual_water_supply='',actual_road_capacity='',
       workforce_proxy_35pct=round((u+r)*.35),workforce_proxy_50pct=round((u+r)*.50),workforce_proxy_65pct=round((u+r)*.65),
       status='comparison_only; climate, water yield, labor, local land and networks unverified')
    if code>=175:
        ci=np.array([clidx[int(y)*W+int(x)] for y,x in zip(yy,xx)])
        ck(cid+' climate rows exact',np.all(cl['rows'][ci]==yy) and np.all(cl['cols'][ci]==xx))
        sup=cl['supported'][ci]; temps=cl['temperature_C_by_lapse'][1][:,ci]; rain=cl['frozen_W58_precip_mm'][:,ci]; good=cl['warm_supported'][ci]
        # coarse neighboring eligible components, no road alignment/width validation.
        um=np.zeros(a.shape,bool); um[yy[use],xx[use]]=True
        labs,nc=label(um);sizes=np.bincount(labs[um]); sh=np.unique(labs[um&coast]);sh=sh[sh>0]
        newcl.append(dict(country_id=cid,stable_grid_index=code,real_model=c['real_model_names_en'],climate_W108_cell_matches=len(ci),W108_thermal_supported_cells=int(sup.sum()),W108_warm_supported_cells=int(good.sum()),W108_frozen_W58_mean_season_precip_mm=round(float(np.mean(rain)),3),W108_6C_lapse_supported_mean_temperature_C=round(float(np.nanmean(temps[:,sup])),3) if sup.any() else '',W108_hypothetical_root_satisfaction_case0_mean=round(float(np.nanmean(cl['soil_case_water_satisfaction'][0,ci][good])),5) if good.any() else '',Hstrict_screen6_components=int(nc),Hstrict_screen6_largest_component=int(sizes[1:].max()) if nc else 0,Hstrict_screen6_coast_connected_cells=int(sizes[sh].sum()),W130_hub_count=len(nh),actual_road_capacity='',actual_water_supply='',actual_climate='',status='W108 frozen atmosphere, C terrain thermal reference only; Hstrict later relief only; not fully coupled'))
        # Avoid assuming actual buildability: use only a specified fraction of coarse qualifying cell, sensitivity.
        # Candidate urban concentration: score coastal access and gentle slope, not actual policy or existing settlements.
        wt=np.where(use,(1/(1+sl))*(1+0.5*coast[m]+0.1*np.log1p(np.maximum(acc[m],0))),0)
        for fraction in [0.02,0.10,1.0]:
            ar=np.where(use,A*1e6*fraction,0); au=integer_allocate(u,wt**2,np.floor(ar/120).astype('i8'))
            ar=np.maximum(ar-au*120,0); rur=integer_allocate(r,wt,np.floor(ar/250).astype('i8'))
            ck(cid+str(fraction)+' urban/rural footprint',np.all(120*au+250*rur<=A*1e6*fraction+1e-5))
            ck(cid+str(fraction)+' eligible only',not (au[~use]+rur[~use]).any())
            scen.append(dict(country_id=cid,available_fraction=fraction,retained_urban_budget=u,retained_rural_budget=r,allocated_urban=int(au.sum()),allocated_rural=int(rur.sum()),unallocated_urban=u-int(au.sum()),unallocated_rural=r-int(rur.sum()),status='conditional allocation, urban-first, exclusive footprint'))
            if fraction==0.10:
                for j,(y,x) in enumerate(zip(yy,xx)):
                    alloc.append(dict(country_id=cid,stable_grid_index=code,cell_id=int(y)*W+int(x),row=int(y),col=int(x),latitude_deg=round(float(np.rad2deg(lat[y])),6),longitude_deg=round((int(x)+.5)*360/W-180,6),Hstrict_height_m=int(v[j]),C_height_m=int(cc[j]),Hstrict_max_neighbor_grade_pct=round(float(sl[j]),5),C_max_neighbor_grade_pct=round(float(slc[j]),5),Hstrict_upstream_cells=int(acc[y,x]),coast_proxy=int(coast[y,x]),eligible6=int(use[j]),score=round(float(wt[j]),6),urban_candidate=int(au[j]),rural_candidate=int(rur[j]),actual_population='',actual_capacity=''))
    rows.append(row)
ck('existing W101 sources present',sum(bool(x['W101_old_candidate']) for x in rows)==172)
ck('global candidate total',sum(x['migration_candidate_total'] for x in rows)==500_000_000)
ck('global candidate urban',sum(x['migration_candidate_urban'] for x in rows)==350_000_000)
ck('global candidate rural',sum(x['migration_candidate_rural'] for x in rows)==150_000_000)
ck('hub count',sum(x['W130_candidate_hubs'] for x in rows)==397)
ck('new cells exact unique',len(alloc)==4043==len({x['cell_id'] for x in alloc}))
ck('new budgets',sum(x['migration_candidate_total'] for x in rows[-5:])==1362179)
ck('actual null all',all(x['actual_population']==x['actual_capacity']=='' for x in rows+alloc))
ck('no detached output',all(a[x['row'],x['col']]==x['stable_grid_index'] for x in alloc))
for code,cid in [(209,'P143'),(173,'P143'),(175,'P144'),(174,'P143')]:
    try:verify_id(code,cid)
    except ValueError:checks.append('negative namespace '+str(code)+cid)
    else:raise AssertionError('wrong namespace accepted')
ck('negative capacity cap',integer_allocate(100,[1,0],[10,100]).sum()==10)
ck('negative zero budget',integer_allocate(0,[1],[10]).sum()==0)
ck('negative no eligible',integer_allocate(100,[0],[100]).sum()==0)
def write(name,items,compress=False):
    buf=io.StringIO();wr=csv.DictWriter(buf,fieldnames=list(items[0]));wr.writeheader();wr.writerows(items);b=buf.getvalue().encode()
    (P/name).write_bytes(gzip.compress(b,mtime=0) if compress else b)
write('new-five-climate-access.csv',newcl);write('country-177-conditions.csv',rows);write('new-five-cell-allocation.csv.gz',alloc,True);write('new-five-footprint-sensitivity.csv',scen)
(P/'source-manifest.json').write_text(json.dumps({'base':base,'sources':src},ensure_ascii=False,indent=2))
(P/'validation.json').write_text(json.dumps({'passed':len(checks),'checks':checks,'detached_cells_retained':int(det.sum()),'actual_population_verified':False,'actual_supply_verified':False,'candidate_population_unchanged':500000000,'cases':scen},ensure_ascii=False,indent=2))
print('PASS',len(checks), 'detached',det.sum()); print(*scen,sep='\n')
