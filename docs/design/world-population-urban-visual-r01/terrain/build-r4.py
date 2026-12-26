from pathlib import Path
import json, math, hashlib, heapq
import numpy as np
from scipy import ndimage as nd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import Normalize
from matplotlib import font_manager
# Reuse only W103 verified mathematical routines and source loader. No W103 output invocation.
W103=Path('/tmp/livs-w103-terrain');S=W103/'trial-v03';O=Path('/tmp/livs-w104-terrain')
src=(S/'build.py').read_text().split('reports=[];panels=[]')[0]
ns={'__file__':str(S/'build.py'),'__name__':'_w103_math_only'};exec(compile(src,str(S/'build.py'),'exec'),ns)
route=ns['route'];metrics=ns['metrics'];limit=ns['limit_slope'];nearest_dist=ns['nearest_dist'];xyz=ns['xyz'];repeat=ns['repeat'];R=ns['R'];Af=ns['Af'];D=ns['D'];C=ns['C'];atlas=ns['atlas'];index=ns['index'];w71=ns['w71'];A=ns['A'];H=ns['H'];W=ns['W'];source=ns['source']
sha=lambda x:hashlib.sha256(x).hexdigest()
pinned=[S/'N08-detail-candidate.npz',S/'N12-detail-candidate.npz',W103/'N08-detail-candidate.npz',W103/'N12-detail-candidate.npz',S/'terrain-review.json',W103/'terrain-review.json',S/'validation.json',D/'world-climate-fronts-r01/balanced/climate-candidate.npz',D/'world-water-network-r01/seasonal-water.npz',D/'world-elevation-r01/elevation-candidate.npz',D/'world-soil-r01/soil-candidate.npz',D/'world-resources-r01/resources-candidate.npz',C/'world-minashiro-r01/nature-patch.npz']
fixed={str(p):sha(p.read_bytes()) for p in pinned}
manifest=json.load(open(D.parent.parent/'recovery-manifest.json'));refs={q['path'][12:]:q['npz_sha256'] for q in manifest['verified']}
for p in pinned:
 if D in p.parents:assert fixed[str(p)]==refs[str(p.relative_to(D))]
r3=json.load(open(S/'terrain-review.json'));r2=json.load(open(W103/'terrain-review.json'))
for q in r3['candidate_records']:assert fixed[str(S/(q['id']+'-detail-candidate.npz'))]==q['container_sha256']
for q in r2['candidate_records']:assert fixed[str(W103/(q['id']+'-detail-candidate.npz'))]==q['container_sha256']
cl=np.load(D/'world-climate-fronts-r01/balanced/climate-candidate.npz');water=np.load(D/'world-water-network-r01/seasonal-water.npz');soil=np.load(D/'world-soil-r01/soil-candidate.npz');res=np.load(D/'world-resources-r01/resources-candidate.npz');nature=np.load(C/'world-minashiro-r01/nature-patch.npz');z0=np.load(D/'world-elevation-r01/elevation-candidate.npz')
L=cl['land_fraction'];base_h=np.where(z0['landmask'],z0['height_m'],0).reshape(H//5,5,W//5,5).mean((1,3))/np.maximum(L,1e-12)
def nbrs(k,m):
 H,W=m.shape;y,x=divmod(k,W)
 for dy,dx in [(-1,0),(1,0),(0,-1),(0,1),(-1,-1),(-1,1),(1,-1),(1,1)]:
  yy,xx=y+dy,x+dx
  if 0<=yy<H and 0<=xx<W and m[yy,xx] and (not(dy and dx) or (m[y,xx] and m[yy,x])):yield yy*W+xx
def breach(z,base,m,locked,seed,src,lats,lons,max_below=15,max_total=170):
 # A locked pit cannot be filled. Search low outlet via costed incision: no locked obstruction crossing.
 a=z.ravel().astype(int);b=base.ravel().astype(int);lock=locked.ravel();level=int(a[src]);goal=seed.ravel()&(a<=level);goal[src]=False;assert m.ravel()[src]
 dist=np.full(a.shape,np.inf);pr=np.full(a.shape,-1,np.int32);dist[src]=0;heap=[(0,src)];end=-1
 while heap:
  v,k=heapq.heappop(heap)
  if v!=dist[k]:continue
  if goal[k]:end=k;break
  for j in nbrs(k,m):
   cut=max(0,a[j]-level)
   if (lock[j] and a[j]>level) or (b[j]-level>max_below) or cut>max_total:continue
   yy,xx=divmod(j,m.shape[1]);y,x=divmod(k,m.shape[1]);lat1,lat2=math.radians(lats[y]),math.radians(lats[yy]);dlon=math.radians(lons[xx]-lons[x]);dx=2*R*math.asin(min(1,math.sqrt(math.sin((lat1-lat2)/2)**2+math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2)))
   cost=dx*(1+2*(cut/30)**2)
   q=v+cost
   if q<dist[j]:dist[j]=q;pr[j]=k;heapq.heappush(heap,(q,j))
 if end<0:return z,{'source':int(src),'status':'no admissible breach under source/locked/cut constraints'}
 path=[end]
 while path[-1]!=src:path.append(int(pr[path[-1]]))
 path=path[::-1];out=a.copy();end_h=a[end]
 # Nonincreasing drainage path may have a flat terrace; preserve all locked cells and native source floor.
 running=level;cuts=[]
 for n,j in enumerate(path[1:],1):
  if lock[j]:assert a[j]<=running;running=a[j];continue
  desired=min(running,max(end_h,level-math.floor((level-end_h)*n/max(1,len(path)-1))))
  value=min(a[j],desired);value=max(value,b[j]-max_below,1)
  if value>running:return z,{'source':int(src),'status':'path meets non-lowerable baseline obstruction'}
  running=value
  if value<a[j]:out[j]=value;cuts.append(j)
 return out.reshape(z.shape).astype(np.int16),{'source':int(src),'status':'conditional outlet breach','outlet_cell':int(end),'outlet_height_m':int(end_h),'source_height_m':level,'route_cells':len(path),'modified_cells':len(cuts),'max_cut_m':int((a-out).max()),'below_original_base_cells':int(np.count_nonzero((out<b)&m.ravel())),'path_cell_indices':path}
def rstats(r,z,m):
 return {'raw_uphill_edges':r['raw_uphill_edges'],'filled_surface_max_raise_m':r['fillmax'],'filled_surface_cells':r['fillcells'],'terminal_kind':r['catchment_counts'],'max_accumulation_km2':float(r['accum'].max()*Af)}
def route_accum(r,values,m):
 a=values.copy().reshape(4,-1);to=r['next'].ravel();acc=r['accum'].ravel();order=np.flatnonzero(m.ravel())[np.argsort(acc[m.ravel()])[::-1]] # downstream high count; reverse for upstream
 for k in order[::-1]:
  if to[k]>=0:a[:,to[k]]+=a[:,k]
 return a.reshape((4,)+m.shape)
def bucket(P,T,Epot,cap,m,scale):
 # illustrative water accounting, no coupled atmosphere or calibrated runoff prediction
 rain=P*scale;soil=np.where(m,cap*.50,0.).astype(float);snow=np.zeros_like(soil)
 data={k:[] for k in ['P','E','runoff','snowfall','melt','storage_change','soil_end','snow_end']};maxres=0.
 for cycle in range(3):
  for j in range(4):
   st=soil+snow;inp=np.where(m,rain[j],0.);snowin=inp*np.clip((2-T[j])/4,0,1);snow+=snowin;melt=np.minimum(snow,np.maximum(T[j],0)*12.0);snow-=melt
   avail=soil+inp-snowin+melt; E=np.minimum(avail,np.maximum(Epot[j],0));avail-=E
   runoff=np.maximum(avail-cap,0);soil=np.minimum(avail,cap);dS=soil+snow-st
   err=inp-E-runoff-dS;maxres=max(maxres,float(np.max(abs(err[m]))))
   if cycle==2:
    for k,v in [('P',inp),('E',E),('runoff',runoff),('snowfall',snowin),('melt',melt),('storage_change',dS),('soil_end',soil),('snow_end',snow)]:data[k].append(v.copy())
 assert maxres<1e-8
 return {k:np.stack(v) for k,v in data.items()},maxres
def source_climate(id,p,cand):
 y0,y1,x0,x1=p['crop_native'];yy,xx=np.meshgrid(np.arange(y0*2,y1*2)//2,np.arange(x0*2,x1*2)//2,indexing='ij');m=p['mask'];coarse=(yy//5,xx//5);prec=cl['precip'][:,coarse[0],coarse[1]].copy();temp=cl['temperature'][:,coarse[0],coarse[1]]-.006*(cand-base_h[coarse]);cap=soil['capacity_mm'][yy,xx].astype(float)
 if id=='N08':
  a,b,c,d=nature['crop'];iy=np.clip(yy-a,0,b-a-1);ix=np.clip(xx-c,0,d-c-1);assert ((yy[m]>=a)&(yy[m]<b)&(xx[m]>=c)&(xx[m]<d)).all();prec[:,m]=nature['precip_seasonal_mm'][:,iy[m],ix[m]];temp[:,m]=nature['temperature_seasonal_C'][:,iy[m],ix[m]]-.006*(cand[m]-p['baseline_repeated_m'][m]);cap[m]=nature['soil_capacity_mm'][iy[m],ix[m]]
 E=water['land_E'][:,coarse[0],coarse[1]]/np.maximum(L[coarse],1e-12)
 # Original W59 E prescribed only as a water-demand proxy; adjust with temperature ratio bounded.
 T0=cl['temperature'][:,coarse[0],coarse[1]]
 if id=='N08':T0[:,m]=nature['temperature_seasonal_C'][:,iy[m],ix[m]]
 E*=np.clip((temp+15)/np.maximum(T0+15,5),.35,1.25)
 source_runoff=water['runoff'][:,coarse[0],coarse[1]]/np.maximum(L[coarse],1e-12)
 return prec,temp,E,np.where(m,cap,0.),source_runoff
panels=[];records=[]
for id in ['N08','N12']:
 p=np.load(S/(id+'-detail-candidate.npz'));r3z=p['candidate_m'];m=p['mask'];base=p['baseline_repeated_m'];locked=p['locked_mask'];coast=p['coast_seed'];border=p['border_seed'];lake=p['lake_seed'];seed=coast|border|lake
 y0,y1,x0,x1=p['crop_native'];lons=(np.arange(x0*2,x1*2)+.5)*360/6000-180;lats=np.degrees(np.arcsin(1-2*(np.arange(y0*2,y1*2)+.5)/3000))
 # Preserve source shoreline, region edges, hubs and existing R3 lowlands below 130 m.
 uplift=np.maximum(0,r3z.astype(float)-base);lowland=m&(r3z<=130);relief_zone=m&~locked&~lowland;geo=xyz(*np.meshgrid(lons,lats));taper=np.sin(np.pi/2*np.clip(nearest_dist(geo,locked|lowland)/8,0,1))**1.4
 rng=np.random.default_rng(4108 if id=='N08' else 4112)
 # Structured, deterministic branch ridges: correlated fields at multiple scales, not unbounded noise.
 f=np.zeros(m.shape)
 for sy,sx,amp in [(5,9,0.52),(2.8,5,0.31),(1.4,2.4,.17)]:
  n=nd.gaussian_filter(rng.normal(size=m.shape),(sy,sx));n=(n-n[m].mean())/max(n[m].std(),1e-8);f+=amp*n
 f=np.tanh(f*.85);rough=np.where(relief_zone,np.minimum(220, uplift*.14)*taper*f,0)
 z=np.rint(r3z+rough).astype(np.int16);z[locked|~m]=r3z[locked|~m];z[lowland]=r3z[lowland];z=limit(z,m,locked,lats,lons)
 stage=route(m,z,coast,border,lake,lats,lons)
 # Erosion illustration: carve larger contributing-area gullies, without disturbing lowlands or locked cells.
 area=stage['accum']*Af;channel=np.maximum(0,np.log2(np.maximum(area,1)/6));incision=np.minimum(155,channel*23)*taper
 incision*=np.clip(uplift/1000,.0,1.0);incision=nd.gaussian_filter(incision,.65)
 incision[~relief_zone]=0;incision=np.minimum(incision,np.maximum(0,z-base)*.40)
 z=np.rint(z-incision).astype(np.int16);z[locked|~m]=r3z[locked|~m];z[lowland]=r3z[lowland];z=limit(z,m,locked,lats,lons)
 r4pre=z.copy();repairs=[]
 # Fill only ordinary unlocked geometric pits; breach locked hub depression where feasible.
 for it in range(4):
  diag=route(m,z,coast,border,lake,lats,lons);dep=(diag['surface']>z)&m
  if not dep.any():break
  lockp=np.flatnonzero(dep.ravel()&locked.ravel())
  if len(lockp):
   for k in lockp:
    if k not in np.flatnonzero((diag['surface']>z).ravel()&locked.ravel()):continue
    z2,rr=breach(z,base,m,locked,seed,int(k),lats,lons)
    repairs.append({'iteration':it,**rr})
    if not np.array_equal(z,z2):
     z=z2;diag=route(m,z,coast,border,lake,lats,lons)
  dep=(diag['surface']>z)&m&~locked
  # Fill <=55 m ordinary local depressions only; larger lake hypotheses remain separately unresolved.
  fill=dep&((diag['surface']-z)<=55)
  if fill.any():
   old=z.copy();z[fill]=np.ceil(diag['surface'][fill]).astype(np.int16)
   repairs.append({'iteration':it,'status':'conditional geometric depression fill (not lake adoption)','cells':int(fill.sum()),'max_raise_m':int(np.max(z.astype(int)-old.astype(int)))})
  z=limit(z,m,locked,lats,lons)
  if not fill.any() and not len(lockp):break
 final=route(m,z,coast,border,lake,lats,lons)
 assert np.array_equal(z[locked],r3z[locked]) and np.array_equal(z[~m],r3z[~m]);assert np.all(z[m]>0)
 ix=np.flatnonzero(final['next'].ravel()>=0);nt=final['next'].ravel()[ix];width=m.shape[1];di=ix[(np.abs(ix//width-nt//width)==1)&(np.abs(ix%width-nt%width)==1)];dt=final['next'].ravel()[di];assert np.all(m.ravel()[(di//width)*width+dt%width]) and np.all(m.ravel()[(dt//width)*width+di%width]);assert np.all(final['accum'].ravel()[nt]>final['accum'].ravel()[ix])
 assert np.all(final['surface'].ravel()[ix]>=final['surface'].ravel()[nt]);assert final['accum'].ravel()[final['next'].ravel()==-1].sum()==m.sum()
 candmetrics=metrics(z,m,lats,lons);assert candmetrics['slope_percent']['max']<=55.001
 # Lowland and relief comparable statistics.
 lowland_change=int(np.count_nonzero(z[lowland]!=r3z[lowland]))
 raw_r3=route(m,r3z,coast,border,lake,lats,lons);r2p=np.load(W103/(id+'-detail-candidate.npz'));r2z=r2p['candidate_m']
 # Analysis of W58 fixed precipitation/temperature lapse; W59 potential evaporation; fixed W64/W71 soil capacity, not post-change validated soil.
 P,T,E,cap,source_runoff=source_climate(id,p,z);scenario={};scenario_arrays={};term=final['next']==-1;kind=final['terminal_kind']
 for scale,label in [(.75,'drier'),(1.0,'reference'),(1.25,'wetter')]:
  v,err=bucket(P,T,E,cap,m,scale); routed=route_accum(final,v['runoff'],m)
  # mm * grid area km² / 1e6 = km³. Three terminal classes strictly separated.
  vol=lambda a:(a[:,m].sum(1)*Af/1e6)
  export={str(k):(routed[:,term&(kind==k)].sum(1)*Af/1e6).tolist() for k in [1,2,3]}
  total=np.array(export['1'])+np.array(export['2'])+np.array(export['3']);assert np.max(abs(total-vol(v['runoff'])))<1e-8
  assert np.max(abs(vol(v['P'])-vol(v['E'])-vol(v['runoff'])-vol(v['storage_change'])))<1e-8
  scenario[label]={'precip_scale':scale,'precip_km3':vol(v['P']).tolist(),'evap_km3':vol(v['E']).tolist(),'runoff_km3_proxy':vol(v['runoff']).tolist(),'storage_change_km3':vol(v['storage_change']).tolist(),'terminal_runoff_km3_proxy':export,'max_cell_water_residual_mm':err}
  if label=='reference':scenario_arrays={**v,'routed_accumulated_runoff_mm_cell':routed}
 out=O/(id+'-R4-detail.npz')
 np.savez_compressed(out,crop_native=p['crop_native'],subdivision=p['subdivision'],mask=m,baseline_repeated_m=base,R3_height_m=r3z,R4_height_m=z,locked_mask=locked,R3_lowland_mask=lowland,roughness_increment_m=np.rint(rough).astype(np.int16),incision_proxy_m=np.rint(incision).astype(np.int16),residual_fill_m=(final['surface']-np.where(m,z,0)).astype(np.float32),diagnostic_next_cell=final['next'],diagnostic_terminal_idx=final['terminal_idx'],diagnostic_terminal_kind=final['terminal_kind'],diagnostic_accum_cells=final['accum'],diagnostic_fill_surface_m=final['surface'].astype(np.float32),fixed_precip_mm=P.astype(np.float32),candidate_temperature_C=T.astype(np.float32),fixed_soil_capacity_mm=cap.astype(np.float32),**{k:a.astype(np.float32) for k,a in scenario_arrays.items()})
 rec={'id':id,'R2':{'height':metrics(r2z,m,lats,lons),'route':next(x['route_candidate'] for x in r2['candidate_records'] if x['id']==id)},'R3':{'height':metrics(r3z,m,lats,lons),'route':rstats(raw_r3,r3z,m)},'R4':{'height':candmetrics,'route':rstats(final,z,m)},'fine_cells':int(m.sum()),'area_km2':float(m.sum()*Af),'all_locks_exact':True,'diagonal_corner_cut_violations':0,'drainage_mask_conserved':True,'R3_lowland_cells':int(lowland.sum()),'R3_lowland_cells_changed_for_correction':lowland_change,'roughness_p99_abs_m':float(np.quantile(abs(rough[m]),.99)),'incision_p99_m':float(np.quantile(incision[m],.99)),'below_original_base_cells':int(np.count_nonzero((z<base)&m)),'repairs':repairs,'seasonal_runoff_sensitivity':scenario,'W59_baseline_runoff_proxy_km3_native_transfer':(source_runoff[:,m].sum(1)*Af/1e6).tolist(),'npz_sha256':sha(out.read_bytes()),'raw_uphill_resolved':final['raw_uphill_edges']==0,'all_diagnostic_pits_resolved':final['fillcells']==0}
 records.append(rec);panels.append((id,m,r2z,r3z,z,final,lons,lats))
 print(id,'R4',rec['R4'],'repairs',[(x['status'],x.get('modified_cells',x.get('cells'))) for x in repairs], 'lowland',lowland_change,'below base',rec['below_original_base_cells'])
# Existing European samples are untouched (not generalized globally).
additional=json.load(open(S/'terrain-review.json'))['additional_Europe_no_terrain_change'];priority={'N11':'priority 1: max 98m, almost flat island relief; verify coastal highlands and actual drainage before local patch','N13':'priority 1: minimum 332m despite Adriatic-like country reference; verify coastline vs inland placement and actual port eligibility; do not force coast','N14':'priority 2: median 1038m/min 40m; compare lowland extent and river plain, G03 broad uplift may over-dominate','N10':'priority 2: min 109m/median 775m/max 1450m; compare lower plains and source catchment, preserve highland where supported'}
for a in additional:a['priority_note']=priority[a['id']]
assert fixed=={str(p):sha(p.read_bytes()) for p in pinned}
review={'status':'WORLD104 R4 separate terrain and watershed prototype; no accepted world layer, actual hydrology, climate or infrastructure','W103_sources_unchanged':True,'original_coarse_and_country_geometry_unchanged':True,'references':r3['reference_urls'],'inputs':fixed,'method':['R3 starts fixed; deterministic correlated multi-scale relief bounded by local uplift and 220m','D8 geodesic steepest descent + no diagonal corner crossing, drainage-assisted small valley incision','Locked hub/shore/border parent cell elevations and mask unchanged; ordinary lowlands preserved unless separately recorded drainage correction','Locked pit uses conditional minimum-cost breach with max 15m below original base and max 170m local cut, otherwise unresolved','Ordinary geometric fill <=55m only; 55 percent diagnostic slope cap, no fictional lake assignment','W58 rainfall fixed ±25% sensitivity only, W59 evap demand proxy temperature adjusted, W64/W71 capacity fixed, W58 lapse -0.006C/m, snow/melt toy bucket with three-cycle spinup and closed mass balance'],'records':records,'additional_Europe_priorities':additional,'limits':['Actual precipitation response to ridge windward/leeward not simulated; ±25% is scenario range not statistical confidence','Soil capacity and material become stale; W65 resource/economic/city and transport must be recalculated before world integration','N12 cross-border terminal handoff remains unresolved; count and volume explicitly separated from sea','R4 geomorphology is generated local candidate; no measured real-world DEM or true physical erosion calibrated','Fine scale 2x equal-area diagnostic ~1.09km²; no village roads/river mesh/fjord coast shape solved','If locked pit or cuts conflict with settlement engineering, require further local review; no automatic global promotion']}
(O/'R4-review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n')
md=['# WORLD104 R4：局地地形・集水再検証（未採用）','','WORLD103 R2/R3 と原本を保持。地形形状の数値候補・集水/水収支は実河川・実気候ではない。','', '## 旧案比較']
for a in records:
 b=a['R3']['route'];c=a['R4']['route'];md.extend(['',f"### {a['id']}",f"- 旧R3最高 {a['R3']['height']['elevation_m']['max']:.0f}m → R4 {a['R4']['height']['elevation_m']['max']:.0f}m。凹凸p99 {a['roughness_p99_abs_m']:.0f}m、谷刻みp99 {a['incision_p99_m']:.0f}m。",f"- 生標高逆勾配 {b['raw_uphill_edges']}→{c['raw_uphill_edges']}、診断上の窪地 {b['filled_surface_cells']}→{c['filled_surface_cells']}、最大充填 {b['filled_surface_max_raise_m']:.0f}→{c['filled_surface_max_raise_m']:.0f}m。",f"- R3低地 {a['R3_lowland_cells']:,}細胞中、排水補正で変わった細胞 {a['R3_lowland_cells_changed_for_correction']}。固定境界・ハブは変化0。",f"- 参考シナリオ年流出 {sum(a['seasonal_runoff_sensitivity']['reference']['runoff_km3_proxy']):.2f} km³（四季モデル区間の和、未校正）。乾燥/湿潤比較 {sum(a['seasonal_runoff_sensitivity']['drier']['runoff_km3_proxy']):.2f}/{sum(a['seasonal_runoff_sensitivity']['wetter']['runoff_km3_proxy']):.2f} km³。越境・内水は海への流出と分離。"])
md+=['','## 欧州追加4国：修正候補の優先度']+['- '+x['id']+' '+x['name_ja']+'：'+x['priority_note'] for x in additional]+['','## 残る検証']+['- '+x for x in review['limits']]
(O/'R4-review.md').write_text('\n'.join(md)+'\n')
font=font_manager.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']=font.get_name()
fig,ax=plt.subplots(2,4,figsize=(18,9),layout='constrained')
for i,(id,m,z2,z3,z4,r,lons,lats) in enumerate(panels):
 maxp=np.unravel_index(np.argmax(np.where(m,z4,-32768)),z4.shape);norm=Normalize(0,3500);cmap=plt.get_cmap('terrain')
 for j,(zz,name) in enumerate([(z2,'R2'),(z3,'R3'),(z4,'R4')]):
  arr=np.full(m.shape+(3,),[.80,.89,.93]);arr[m]=cmap(norm(zz[m]))[:,:3];ax[i,j].imshow(arr,interpolation='nearest');ax[i,j].set_title(f'{id} {name} | {zz[m].max()}m');ax[i,j].set_xticks([]);ax[i,j].set_yticks([]);ax[i,j].axhline(maxp[0],color='#8e3428',lw=.5,ls='--')
 y=maxp[0]
 for zz,label,col in [(z2,'R2','#8896a3'),(z3,'R3','#607f92'),(z4,'R4','#b65231')]:ax[i,3].plot(lons,np.where(m[y],zz[y],np.nan),label=label,color=col)
 ax[i,3].set_ylim(0,3700);ax[i,3].grid(alpha=.3);ax[i,3].set_title('最高点緯線の断面');ax[i,3].set_xlabel('経度（°）');ax[i,3].set_ylabel('標高（m）');ax[i,3].legend()
fig.suptitle('WORLD104｜同じ領域の地形比較（R2・R3・R4候補）',fontsize=20);fig.colorbar(plt.cm.ScalarMappable(norm=Normalize(0,3500),cmap=plt.get_cmap('terrain')),ax=ax[:,:3].ravel().tolist(),orientation='horizontal',shrink=.8,label='Elevation (m), unadopted diagnostic terrain');fig.savefig(O/'R4-terrain-comparison.png',dpi=150,facecolor='#f8fafb');plt.close(fig)
fig,ax=plt.subplots(1,2,figsize=(13,8),layout='constrained')
for a,(id,m,z2,z3,z4,r,lons,lats) in zip(ax,panels):
 width=m.shape[1];kind=r['terminal_kind'].ravel();next=r['next'].ravel();acc=r['accum'].ravel();idx=np.flatnonzero((next>=0)&(acc*Af>=20));nt=next[idx];seg=np.stack([np.stack([idx%width,idx//width],1),np.stack([nt%width,nt//width],1)],1);colors=np.array(['#286c91','#be6b35','#775ac0'])[kind[idx]-1];arr=np.full(m.shape+(3,),[.83,.89,.93]);arr[m]=plt.get_cmap('Greys')(.16+.65*np.clip(z4[m]/3500,0,1))[:,:3];a.imshow(arr,interpolation='nearest');a.add_collection(LineCollection(seg,colors=colors,linewidths=.55+np.minimum(1.5,np.log10(acc[idx])/3)));a.set_xticks([]);a.set_yticks([]);a.set_title(id+' R4 診断流路')
from matplotlib.lines import Line2D
fig.legend(handles=[Line2D([0],[0],color=c,lw=3,label=l) for c,l in [('#286c91','海岸へ'),('#be6b35','国境で保留'),('#775ac0','既存内水へ')]],loc='lower center',ncol=3)
fig.suptitle('WORLD104｜集水面積20 km²以上の診断流路（実河川ではない）',fontsize=18);fig.savefig(O/'R4-drainage.png',dpi=150,facecolor='#f8fafb');plt.close(fig)
print('complete',[(a['id'],a['raw_uphill_resolved'],a['all_diagnostic_pits_resolved']) for a in records])
