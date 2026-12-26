#!/usr/bin/env python3
"""W109: native-grid W62/64/65 structural + staged seasonal candidate (not resource inventories).
Usage: python build.py SOURCE OUT [--terrain PATCH] [--accum BINARY --spill BINARY] [--climate NPZ --water NPZ]
Terrain patch applies after W51+W71+W107C; dimensions 1500×3000. Seasonal files 4×300×600."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('out')
for v in ['terrain','accum','spill','climate','water']:p.add_argument('--'+v)
p.add_argument('--sample-only',action='store_true')
a=p.parse_args();s=Path(a.source);o=Path(a.out);o.mkdir(exist_ok=True,parents=True)
def read(f):return np.load(s/f)
def fh(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def ah(q):return hashlib.sha256(q.tobytes()).hexdigest()
w=read('elevation-candidate.npz');h=w['height_m'].copy();old=w['landmask'].copy();oldsea=w['oceanmask'].copy()
q=read('island-patch.npz');r0,r1,c0,c1=q['crop'];h[r0:r1,c0:c1]=q['height_m'];old[r0:r1,c0:c1]=q['landmask'];oldsea[r0:r1,c0:c1]=q['oceanmask']
q=read('terrain-C-patch.npz');h[q['rows'],q['cols']]=q['height_m']
if a.terrain:
 q=np.load(a.terrain);v=q['height_m'];idx=q['cell_id'] if 'cell_id' in q else q['rows'].astype('i8')*3000+q['cols'];h.ravel()[idx]=v
q=read('combined-land-topology.npz');L=q['landmask'];O=q['largest_ocean_4near'];J=~(L|O)
assert L.sum()==1664541 and (L&~old).sum()==31755 and not np.any(old&~L)
assert np.all(h[L]>0) and np.all(h[O]<0)
country=read('territorial-allocation-candidate.npz')['territorial_index_candidate'];assert np.array_equal(country>0,L)
# Source W62 native relief gradient; actual spherical cell-center distances, ignore water edges.
H,W=L.shape;R=1250.;A=4*np.pi*R**2/L.size;ids=np.flatnonzero(L.ravel());lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180
if a.sample_only:
 sel=(~old).ravel()[ids].copy()
 # exact original W62 circles, preselect row latitude to avoid full-world distance arrays.
 for site in json.load(open(s/'biome-review.json'))['representative_regions']:
  slon,slat=np.radians(site['lon_lat']);rr=site['radius_km'];cand=np.abs(lat[ids//W]-site['lon_lat'][1])<=np.degrees(rr/R)+1e-6
  us=np.flatnonzero(cand);u=ids[us];phi=np.radians(lat[u//W]);lam=np.radians(lon[u%W]);dist=2*R*np.arcsin(np.sqrt(np.clip(np.sin((phi-slat)/2)**2+np.cos(phi)*np.cos(slat)*np.sin((lam-slon)/2)**2,0,1)))
  sel[us[dist<=rr]]=True
 ids=ids[sel]
iy=ids//W;ix=ids%W;latv=lat[iy];lonv=lon[ix];hv=h.ravel()[ids].astype(np.float32)
dx=(2*R*np.arcsin(np.cos(np.radians(lat))*np.sin(np.pi/W)))[:,None]*1000;dy=R*np.abs(np.diff(np.radians(lat)))*1000
hf=h.astype(np.float32);gx=np.maximum(np.where(np.roll(L,1,1),np.abs(hf-np.roll(hf,1,1))/dx,0),np.where(np.roll(L,-1,1),np.abs(hf-np.roll(hf,-1,1))/dx,0));gy=np.zeros_like(hf);ns=np.abs(np.diff(hf,axis=0))/dy[:,None]*(L[1:]&L[:-1]);gy[1:]=ns;gy[:-1]=np.maximum(gy[:-1],ns);slope=np.hypot(gx,gy);sl=slope.ravel()[ids].astype(np.float32)
def near(mask,n=3):return ndi.maximum_filter(mask.astype(np.uint8),size=2*n+1,mode=('nearest','wrap')).astype(bool)
coastal=near(O).ravel()[ids];water_context=near(J).ravel()[ids];features=json.load(open(s/'zones.json'))['features']
def distance(points):
 v=np.full(len(ids),np.inf,np.float32)
 for aa,b in zip(points[:-1],points[1:]):
  cx=np.cos(np.radians((aa[1]+b[1])/2));x=((lonv-aa[0]+180)%360-180)*cx;y=latv-aa[1];bx=((b[0]-aa[0]+180)%360-180)*cx;by=b[1]-aa[1];t=np.clip((x*bx+y*by)/(bx*bx+by*by),0,1)
  v=np.minimum(v,np.hypot(x-bx*t,y-by*t)*np.pi*R/180)
 return v
dm={f['id']:distance(f['points']) for f in features if f['id'] in ['G01','G02','G03','G04','G05','G06','G07','G08','G09']}
young=np.minimum.reduce([dm[x] for x in ['G01','G05','G07']]);aged=np.minimum.reduce([dm[x] for x in ['G03','G06','G08','G09']]);m=np.ones(len(ids),np.uint8)
m[(aged<100)&(hv>100)]=2;m[(young<85)&(hv>300)]=3;m[((dm['G02']<65)&(lonv>110))|((dm['G04']<45)&(hv>350))]=4
# Not all new continental/ocean-floor substrate has a mapped lithology. m is geometric motif only.
prospect=(np.minimum(dm['G02'],dm['G07'])<65).astype(np.uint8)+2*(np.minimum(dm['G01'],dm['G05'])<65)+4*(aged<65)+8*(dm['G04']<60)
river_near=None;fill=None;alluv=None
if a.accum and a.spill:
 acc=np.fromfile(a.accum,'<i4').reshape(L.shape);diag=np.fromfile(a.spill,'<i4').reshape(L.shape)
 assert np.all(acc[L]>0) and np.all(acc[~L]==0) and np.all(diag[L]>=h[L])
 reach=(acc*A>=1000)&L;alluv=near(reach,1).ravel()[ids]&(sl<.045);river_near=near(reach,3).ravel()[ids];fill=(diag>h).ravel()[ids];m[alluv&(hv<1800)]=5
x=(country.ravel()[ids]>=175)&(country.ravel()[ids]<=179);new=(~old).ravel()[ids]
assert int(x.sum())==4043
fields={'slope_3p5pct_geometry':sl<=.035,'slope_4p5pct_geometry':sl<.045,'coast_context_7x7':coastal,'unresolved_inland_water_context_7x7':water_context,'prospect_proximity_prior_only':prospect>0}
if river_near is not None:fields.update({'drainage_near':river_near,'positive_spill_fill':fill,'deposition_geometry_proxy':alluv})
by={};C=country.ravel()[ids]
for nm,mask in [('sample_union' if a.sample_only else 'all_land',np.ones(len(ids),bool)),('restored_land',new)]+[(f'P{i+143}',C==175+i) for i in range(5)]:
 by[nm]={'cells':int(mask.sum()),'area_km2':float(mask.sum()*A),'slope_percent_p50_p95_max':np.percentile(sl[mask]*100,[50,95,100]).tolist(),'conditional_geometry_area_km2':{k:float(np.sum(v&mask)*A) for k,v in fields.items()},'material_geography_only_counts':{str(k):int(np.sum((m==k)&mask)) for k in range(1,6)}}
# Dynamic conditional screen: only if atmosphere, matching W59 seasonal water and routing are available.
result={'status':'structural diagnostic only','source_SHA256':{f.name:fh(f) for f in s.iterdir() if f.suffix in ['.npz','.json','.py']},'height_SHA256':ah(h),'land_SHA256':ah(L),'source_W62_W64_W65':'8b298edab8733e044cf81ce68df84f2ab5e67f0c','area_per_cell_km2':A,'regional':by,'physical_reserves':None,'potable_supply':None,'harvest_yield':None,'dynamic':None}
if a.climate and a.water and river_near is not None:
 c=np.load(a.climate);s0=np.load(a.water);lf=L.reshape(300,5,600,5).mean((1,3));assert np.allclose(c['land_fraction'],lf,rtol=0,atol=1e-10) and np.allclose(s0['land_fraction'],lf,rtol=0,atol=1e-10)
 ci=(iy//5,ix//5);land_h=np.where(L,h,0).reshape(H//5,5,W//5,5).mean((1,3))/np.maximum(lf,1e-12)
 T=c['temperature'][:,ci[0],ci[1]].astype(np.float32)-.006*(hv-land_h[ci]).astype(np.float32);rain=c['precip'][:,ci[0],ci[1]].astype(np.float32)
 snow=s0['snowfall'][:,ci[0],ci[1]]/lf[ci];melt=s0['melt'][:,ci[0],ci[1]]/lf[ci];liq=np.maximum(0,rain-snow+melt).astype(np.float32)
 need=(128*np.clip(.20+.055*np.maximum(T+4,0),.10,2.6)*np.clip((T+5)/10,.15,1)).astype(np.float32);warm=T.max(0);cold=T.min(0);annual=rain.sum(0);pmin=rain.min(0);grow=T>5;gneed=np.where(grow,need,0).sum(0)
 # W64 material temp-dependent mask, C7 grounded-ice not reused: high latitude and cold screen held unresolved.
 m[(np.abs(latv)>55)&(warm<15)&(hv>50)]=6;m[alluv&(hv<1800)]=5
 depth0=np.array([0,.9,1.1,.55,.85,1.35,.35],np.float32)[m];frac=np.array([0,.12,.14,.09,.14,.16,.10],np.float32)[m];stone0=np.array([0,.18,.18,.42,.25,.08,.4],np.float32)[m]
 depth=depth0*(.25+.75*np.exp(-sl/.085))*np.clip((warm+4)/14,.30,1);stone=np.clip(stone0+.22*(1-np.exp(-sl/.10)),0,.8);cap=(1000*depth*frac*(1-stone)).astype(np.float32)
 def soil(cap):
  st=np.zeros(len(ids),np.float32)
  for y in range(6):
   rat=[];err=0.
   for j in range(4):
    oldst=st.copy();av=st+liq[j];up=np.minimum(need[j],av);rem=av-up;ex=np.maximum(rem-cap,0);st=rem-ex
    err=max(err,float(np.abs(oldst+liq[j]-up-ex-st).max()));rat.append(up/np.maximum(need[j],.001))
   assert err<.001
  rat=np.stack(rat);return np.where(grow,rat*need,0).sum(0)/np.maximum(gneed,.001),(grow&(rat<.6)).sum(0),err
 def classify(actual,dry):
  code=np.full(len(ids),5,np.uint8);cf=(warm>=10)&(warm<20)&(cold<-10)&(annual>=200);code[cf]=9;temp=(warm>=10)&~cf
  code[temp&(annual>=1000)&(pmin>=85)&(actual>=.75)]=4;code[temp&((annual<600)|((warm-cold>=25)&(annual<850)&(warm>=20))|(actual<.72))]=6;code[temp&(annual<450)&(actual<.84)]=7;code[temp&(annual<250)]=8
  code[(warm>=20)&(cold>=10)&(annual>=450)&(dry>=1)]=3;trop=(cold>=18)&(warm>=20);wet=(annual>=1200)&(pmin>=120)&(actual>=.8)
  code[trop&wet]=1;code[trop&~wet&(annual>=450)]=2;code[trop&(annual<450)]=7;code[trop&(annual<250)]=8;code[warm<10]=10;code[warm<=0]=11;return code
 actual,dry,err=soil(cap);bio=classify(actual,dry);low=classify(*soil(cap*.7)[:2]);high=classify(*soil(cap*1.3)[:2]);uncertain=(low!=bio)|(high!=bio)
 # C7 and lake recalculation not available: cannot assert hydrology overlay or ice suitability. 
 candidate=(np.abs(latv)<55)&~fill&~water_context
 thermal=(warm>=15)&(grow.sum(0)>=2);terrain=(sl<=.035)&(depth>=.45)&candidate;rainfed=terrain&thermal&(actual>=.75)&(dry<=1)
 # These are necessary proxy screens only, no yield, habitat assignment, irrigation rights, or dependable water supplies.
 needswater=terrain&thermal&~rainfed;forest=candidate&(np.isin(bio,[1,4,5,9])|(np.isin(bio,[2,3,6])&(actual>=.80)&(depth>=.5)))&(depth>=.3)&(sl<.18)
 dyn={}
 for nm,mask in [('sample_union' if a.sample_only else 'all_land',np.ones(len(ids),bool)),('restored_land',new)]+[(f'P{i+143}',C==175+i) for i in range(5)]:
  dyn[nm]={'biome_potential_counts':{str(k):int(np.sum((bio==k)&mask)) for k in range(1,12)},'sensitive_cells':int((uncertain&mask).sum()),'conditional_rainfed_screen_km2':float((rainfed&mask).sum()*A),'conditional_needswater_screen_km2':float((needswater&mask).sum()*A),'conditional_forest_screen_km2':float((forest&mask).sum()*A),'root_capacity_mm_mean':float(cap[mask].mean()),'water_satisfaction_mean':float(actual[mask].mean())}
 # Revisit fixed W62 representative site polygons using exact coordinate/radius, compare uncorrected thermal classes.
 old_sites=json.load(open(s/'biome-review.json'))['representative_regions'];sites=[]
 for site in old_sites:
  lo,la=np.radians(site['lon_lat']);rr=site['radius_km'];cand=np.abs(latv-site['lon_lat'][1])<=np.degrees(rr/R)+1e-6
  u=np.flatnonzero(cand);phi=np.radians(latv[u]);lam=np.radians(lonv[u]);dist=2*R*np.arcsin(np.sqrt(np.clip(np.sin((phi-la)/2)**2+np.cos(phi)*np.cos(la)*np.sin((lam-lo)/2)**2,0,1)))
  y=u[dist<=rr];desired=site['expected_code'];share=float(np.isin(bio[y],desired).mean()) if len(y) else None
  sites.append({'id':site['id'],'cells':len(y),'prior_W62_expected_share':site['expected_share'],'new_uncorrected_expected_share':share,'expected_code':desired,'sensitivity_share':float(uncertain[y].mean()) if len(y) else None,'ice_override_recomputed':False,'formal_pass':None})
 result.update(status='conditional dynamic biome/soil/resource screen; W61 lake and W63 ice not recalculated, no final resource overlay',dynamic={'climate_sha256':fh(a.climate),'water_sha256':fh(a.water),'root_bucket_residual_mm':err,'regional':dyn,'W62_17_sites_raw_thermal_water_revisit':sites})
 # Native land-only canonical arrays (indices implied by exact L hash, row-major flatnonzero).
 # Separate compressed blocks by type, avoiding redundant full grid zeros and derived copies.
 flags=rainfed.astype(np.uint8)+2*needswater.astype(np.uint8)+4*forest.astype(np.uint8)
 # All canonical masks/codes can be reconstructed to full grid by filling zeros at nonland.
 # W110 compact output: preserve all computed decoded hashes below, no duplicate global arrays.
 result['dynamic']['computed_global_hashes_not_saved']={'land_order':'row-major selected native lands, all new plus 17 original W62 circles' if a.sample_only else 'np.flatnonzero(exact landmask.ravel()), row major','land_cells':len(ids),'resource_bits':'1 rainfed conditional, 2 needswater conditional, 4 forest conditional','hashes':{k:ah(v) for k,v in [('material_motif',m),('raw_biome_code',bio),('soil_sensitive',uncertain),('conditional_resource_bits',flags),('capacity_mm',cap),('satisfaction',actual)]}}
 np.savez_compressed(o/'new-land-codes.npz',cell_id=ids[new],biome_code=bio[new],soil_sensitive=uncertain[new],conditional_resource_bits=flags[new])
 # W110 structural inputs unchanged, not repeated.
result['W110_conditional']={'sample_only':a.sample_only,'formal_ecology_adoption':False,'W59_columns_from_same_matched_atmosphere_only':True,'no_new_lake_or_ice_or_geology':True}
if a.terrain:result['terrain_patch_sha256']=fh(a.terrain)
if a.accum:result['accum_sha256']=fh(a.accum);result['spill_sha256']=fh(a.spill)
(o/'review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ['status','regional','dynamic']},ensure_ascii=False)[:12000])
