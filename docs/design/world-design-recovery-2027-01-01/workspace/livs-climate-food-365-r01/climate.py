from pathlib import Path
import numpy as np, csv, json, math, hashlib
from scipy.ndimage import distance_transform_edt
P=Path(__file__).resolve().parent;B=P.parent
def read(p,d='\t'):return list(csv.DictReader((B/p).open(encoding='utf-8-sig'),delimiter=d))
def wr(n,rs):
 with (P/n).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
def sha(p):return hashlib.sha256((B/p).read_bytes()).hexdigest()
geo='livs-minashiro-south-r02/N08-geography-design-r02.npz';old='livs-modern-geography-r01/Hstrict-exact-geography.npz'
g=np.load(B/geo);f=np.load(B/old);land=g['land'].astype(bool);sea=g['sea'].astype(bool);own=g['territory'];z=g['z'];H,W=land.shape;N=H*W;area=4*np.pi*1250**2/N
G=read('livs-history-society-r05/geo-177-crosswalk.tsv');C=sorted(x['country_id'] for x in G);idx={x['country_id']:int(x['stable_grid_index']) for x in G};k=np.array([idx[c] for c in C]);uc=np.flatnonzero(land.ravel()&np.isin(own.ravel(),k));ix=own.ravel()[uc].astype(int)
assert len(C)==177
days=np.array([31,28,31,30,31,30,31,31,30,31,30,31]);assert days.sum()==365
cal=np.cumsum(days)-days/2
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H))
# Approximate coastal distance with longitude wrap; the equal-area grid is not a constant-distance grid.
dgrid=distance_transform_edt(np.concatenate([~sea,~sea,~sea],axis=1))[:,W:2*W]
dcoast=dgrid.ravel()[uc]*2.05
coast=np.exp(-dcoast/145)
y=uc//W;LA=lat[y];absla=abs(LA);Z=z.ravel()[uc].astype(float)
# Agriculture eligibility in coarse grid: neighbor grade ceiling 6%, with exclusion of South archipelago candidate (no crop credit).
ew=2*1250*np.arcsin(np.cos(np.radians(lat))*np.sin(np.pi/W));ns=1250*abs(np.diff(np.radians(lat)));maxg=np.zeros(len(uc))
for delta in (1,-1,W,-W):
 if abs(delta)==1:ne=y*W+(uc%W+delta)%W;valid=np.ones(len(uc),bool);length=ew[y]
 else:
  ne=np.clip(uc+delta,0,N-1);valid=(ne//W!=y)&((ne//W-y)==delta//W);length=ns[np.minimum(np.minimum(y,ne//W),H-2)]
 hdiff=abs(Z-z.ravel()[ne].astype(float)); maxg=np.maximum(maxg,np.where(valid&land.ravel()[ne],hdiff/(length*1000),0))
southrows=read('livs-minashiro-south-r02/island-drainage-design.tsv');south={int(r['cell']):r['island'] for r in southrows};assert len(south)==69
soutmask=np.isin(uc,list(south));elig=(maxg<=.06)&~soutmask
# Climate proxy: temperature latitude/elevation, ocean moderation, solar-season amplitude,
# rainfall thermal/moisture bands and continentality. No claimed resolved atmospheric circulation.
thermalmean=29-0.0045*absla**2-0.0062*np.maximum(Z,0)
amp=(2.2+0.16*absla)*(1+0.42*(1-coast))
# equatorial moisture + mid-latitude maritime band; subtropical dry belt + cold polar moisture decline
equator=1180*np.exp(-(absla/17)**2);mid=650*np.exp(-((absla-49)/18)**2);base=(230+equator+mid)*(0.56+0.65*coast)
# monsoon summer precipitation enhances nearby low latitude coast; altitude relative proxy, cap to physical sensitivity.
monsoon=0.48*np.exp(-((absla-23)/15)**2)*coast
oro=np.clip(1+Z/4000,0.75,1.65);base=np.clip(base*oro,90,2400)
# Monthly area-weighted physical and farm climate with daily solar phase, southern reversed.
temp=np.empty((12,len(uc)),np.float32);rain=temp.copy()
southcl=read('livs-minashiro-south-r02/monthly-climate-design.tsv')
for m,dy in enumerate(days):
 season=np.cos(2*np.pi*(cal[m]-200)/365)*np.where(LA>=0,1,-1)
 temp[m]=thermalmean+amp*season
 wetseason=1+(monsoon+0.24*np.exp(-((absla-50)/18)**2)*(-1))*season
 rain[m]=np.clip(base*dy/365*wetseason,0,None)
 for name in sorted(set(south.values())):
  local=np.isin(uc,[v for v,n in south.items() if n==name]);sr=next(r for r in southcl if r['island']==name and int(r['month'])==m+1);temp[m,local]=float(sr['air_C']);rain[m,local]=float(sr['rain_mm'])
# Exclude R02 South regional cells from national water and farm calculation: separate budget below, no double count.
main=~soutmask;ct=np.bincount(ix,weights=main,minlength=400);ctf=np.bincount(ix,weights=elig,minlength=400);assert np.all(ct[k]>0)
def mean(a,mask,counts):return np.bincount(ix,weights=a*mask,minlength=400)[k]/np.maximum(1,counts[k])
# Thermal growing score, per cell, by crop (bounded temperature only, no biological qualification).
profiles={'staple':(8,27,36,120),'produce':(5,24,36,75),'pulse':(10,25,35,110),'oil':(9,26,36,130),'animal':(0,20,37,365)}
# temperature response triangular with a plateau near optimal; animal more tolerant by husbandry sensitivity.
def suitability(t,k):
 lo,opt,hi,_=profiles[k];return np.clip(np.minimum((t-lo)/max(1,opt-lo-5),(hi-t)/max(1,hi-opt-4)),0,1)
rows=[];suitrows=[];cases={'NORMAL':(1.,0.),'DRY_HOT':(.55,2.),'WET_COOL':(1.25,-1.)}
# monthly snow ledger initialized zero, warm-up then report second year; retained frozen water is not accessible.
for sc,(rf,dt) in cases.items():
 snow=np.zeros(len(uc),np.float64)
 for yr in range(2):
  for m,dy in enumerate(days):
   T=temp[m]+dt;R=rain[m]*rf;frozen=np.clip((2-T)/4,0,1);snowfall=R*frozen;snow+=snowfall
   melt=np.minimum(snow,np.maximum(T,0)*dy*1.2);snow-=melt;liq=R-snowfall+melt
   # bounded fraction for surface-water capture, reserve 70% of runoff and all infiltration.
   runoff=liq*np.clip(.23+.0001*np.maximum(Z,0)+.12*(R/(R+70)),.2,.58)
   captured=runoff*.30
   if yr==0:continue
   a=[mean(u,main,ct) for u in (T,R,snowfall,melt,liq,runoff,captured,snow)]
   fa=[mean(u,elig,ctf) for u in (T,liq,captured)]
   for i,c in enumerate(C):
    rows.append(dict(scenario=sc,country_id=c,month=m+1,days=int(dy),area_km2=round(ct[idx[c]]*area,6),eligible_farm_cells=int(ctf[idx[c]]),country_air_C=round(a[0][i],4),precip_mm=round(a[1][i],4),snowfall_mm=round(a[2][i],4),snowmelt_mm=round(a[3][i],4),liquid_mm=round(a[4][i],4),runoff_mm=round(a[5][i],4),nonfarm_capture_mm=round(a[6][i],4),snow_end_mm=round(a[7][i],4),farm_air_C=round(fa[0][i],4),farm_liquid_mm=round(fa[1][i],4),farm_capture_mm=round(fa[2][i],4),actual_climate=False))
   for commodity in profiles:
    su=suitability(T,commodity);avg=mean(su,elig,ctf)
    for i,c in enumerate(C):suitrows.append(dict(scenario=sc,country_id=c,month=m+1,commodity=commodity,thermal_activity=round(avg[i],6),candidate_cycle_days=profiles[commodity][3],actual_crop=False))
wr('country-month-climate.tsv',rows);wr('crop-month-thermal.tsv',suitrows)
# Map at full land-cell resolution per month, downsampled visualization later; archive annual rain and temperatures on coarse 1500×3000.
grid=np.full((3,H*W),np.nan,np.float32);grid[0,uc]=rain.sum(0);grid[1,uc]=(temp*days[:,None]).sum(0)/365;grid[2,uc]=temp.max(0)-temp.min(0)
np.savez_compressed(P/'world-climate-proxy.npz',annual_rain_mm=grid[0].reshape(H,W),annual_air_C=grid[1].reshape(H,W),seasonal_air_range_C=grid[2].reshape(H,W))
# Update local routing only on the 69 island cells. Preserve 1,664,504 other legacy land graph nodes.
old_next=f['next'].ravel();next2=old_next.copy();old_l=f['land'].ravel().astype(bool);rank=f['rank'].ravel();out=f['out'].ravel().copy()
for r in southrows:
 u,v=int(r['cell']),int(r['drains_to']);isout=r['outlet']=='True';next2[u]=-1 if isout else v;out[u]=u+1 if isout else 0
for r in sorted(southrows,key=lambda x:(x['island'],int(x['rank']))):
 u=int(r['cell']);v=next2[u]
 if v>=0:assert out[v]>0;out[u]=out[v]
other=old_l&~np.isin(np.arange(N),list(south));assert not np.isin(next2[other],list(south)).any()
# All legacy next links preserved except new local island drainage. Basin country membership: geometric, no transboundary supply granted.
land_ids=np.flatnonzero(land.ravel());vv=next2[land_ids];assert ((vv==-1)|land.ravel()[np.maximum(vv,0)]).all()
pair=(ix.astype(np.int64)<<32)+out[uc].astype(np.int64);unique,count=np.unique(pair,return_counts=True)
basinrows=[]
for key,n in zip(unique,count):
 i=int(key>>32);o=int(key&0xffffffff);basinrows.append(dict(country_id=next(c for c in C if idx[c]==i),outlet_id=o,contributing_owned_cells=int(n),area_km2=round(n*area,6),actual_discharge=False))
wr('country-basin-membership.tsv',basinrows)
np.savez_compressed(P/'revised-drainage-topology.npz',next=next2.reshape(H,W),out=out.reshape(H,W))
audit=dict(world_days=365,world_day_real_min=185,climate_scenarios=len(cases),territorial_cells=len(uc),world_land_cells=len(land_ids),N08_south_coarse_cells=len(south),N08_south_separate=True,full_atmosphere_physics=False,actual_hydrology=False,owned_basin_records=len(basinrows),climate_rows=len(rows),crop_thermal_rows=len(suitrows),original_geography_sha=sha(old),revised_geography_sha=sha(geo),source_climate_is_R02_design=True)
(P/'climate-audit.json').write_text(json.dumps(audit,indent=2))
print(audit)
