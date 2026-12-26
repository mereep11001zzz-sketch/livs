#!/usr/bin/env python3
"""W105 candidate hubs + catchments, original IDs retained, not actual travel. Read-only fixed sources."""
from pathlib import Path
import argparse, csv, json, hashlib, numpy as np
from scipy import ndimage as ndi
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra, connected_components
P=Path(__file__).resolve().parent
ap=argparse.ArgumentParser()
ap.add_argument('--atlas-dir',type=Path,default=P/'source')
ap.add_argument('--nature-dir',type=Path,default=Path('/tmp/livs-w101-nature/docs/design'))
ap.add_argument('--r4',type=Path,default=Path('/tmp/livs-w104-terrain/N08-R4-detail.npz'))
ap.add_argument('--tables-dir',type=Path,default=Path('/tmp/livs-w101-integration/country-source/docs/design'))
ap.add_argument('--population',type=Path,default=Path('/tmp/livs-w105-population/population-candidate.npz'))
args=ap.parse_args(); A=args.atlas_dir; N=args.nature_dir; T=args.tables_dir
H,W=1500,3000;R=1250.;CELL_A=4*np.pi*R*R/(H*W)
checks=[]
def check(k,v): checks.append(dict(check=k,pass_=bool(v)));assert v,k
def hasharr(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def gitblob(p):
 b=p.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def lonlat(y,x,sub=1):
 lat=np.arcsin(1.-2*(np.asarray(y)+.5)/(H*sub));lon=np.radians((np.asarray(x)+.5)*360/(W*sub)-180);return lon,lat
def gc(x1,y1,x2,y2,sub=1):
 lo1,la1=lonlat(y1,x1,sub);lo2,la2=lonlat(y2,x2,sub)
 a=np.sin((la2-la1)/2)**2+np.cos(la1)*np.cos(la2)*np.sin((lo2-lo1)/2)**2
 return 2*R*np.arcsin(np.sqrt(np.clip(a,0,1)))
def allocation(arr,target):
 arr=arr.astype(np.int64); tot=int(arr.sum());prod=arr*int(target);q=prod//tot;rem=prod%tot
 diff=int(target)-int(q.sum());check('allocation remainder within cells',0<=diff<=len(q))
 if diff:q[np.argsort(-rem,kind='stable')[:diff]]+=1
 return q
atlas=np.load(A/'effective-atlas.npz')['territorial_index'];atlasold=np.load(A/'atlas.npz')['territorial_index']
ip=np.load(A/'island-patch.npz');npch=np.load(A/'nature-patch.npz')
oldp=np.load(A/'population-legacy.npz')['population'];oldu=np.load(A/'urban-legacy.npz')['urban_population']
h0=np.load(N/'world-elevation-r01/elevation-candidate.npz')['height_m']
h60=np.load(N/'world-water-terrain-r01/elevation-candidate.npz')['height_m']
check('W51 fixed height decoded hash',hasharr(h0)=='95440513468b98adff1e760bd03559bb6891e94e68645fde585afb4a484df131')
check('W60 separate height decoded hash',hasharr(h60)=='3871e0179e23ce644ce41cb998a740cf37aa49e18f335871e44fa17b570c97e1')
R65=np.load(N/'world-resources-r01/resources-candidate.npz')
yy0,yy1,xx0,xx1=npch['crop'];S=(slice(yy0,yy1),slice(xx0,xx1))
check('W71 island mask matches effective atlas',np.array_equal(npch['island_mask'],atlas[S]==8))
check('W71 effective country cell count',int((atlas==8).sum())==5345)
h=h0.copy();h[S]=ip['height_m']
fields={}
for k in ['water_overlay','rainfed','water_limited','waterbody_near','drainage_near','coast_near','terrain_eligible']:
 f=R65[k].copy()
 if k in npch.files:
  new=npch['island_mask'];rem=(atlasold[S]==8)&~new
  f[S][rem]=0; f[S][new]=npch[k][new]
 fields[k]=f
hubrows=list(csv.DictReader((T/'world-cities-r01/urban-centers.tsv').open(),delimiter='\t'))
targets={'N08':(8,4872300,1549404,4),'N10':(10,2327920,1666183,3)}
p_grid=None
if args.population.exists():
 p_grid=np.load(args.population);check('ledger grid shape',p_grid['urban_population'].shape==(H,W) and p_grid['rural_population'].shape==(H,W))
def graph(mask,elev,origin,sub,threshold,weight=True):
 """4-neighbor edges only, no water shortcuts or corner-crossing; physical length + arbitrary topography score."""
 gy,gx=np.where(mask); nodes=np.full(mask.shape,-1,np.int32);nodes[gy,gx]=np.arange(len(gy),dtype=np.int32)
 y0,x0=origin; f=[];t=[];d=[];edge_grade=[]
 for dy,dx in ((1,0),(0,1)):
  ys=gy+dy;xs=gx+dx;valid=(ys<mask.shape[0])&(xs<mask.shape[1])
  n0=np.flatnonzero(valid);n0=n0[mask[ys[n0],xs[n0]]]; yy=gy[n0];xx=gx[n0]; y2=ys[n0];x2=xs[n0]
  leng=gc(xx+x0,yy+y0,x2+x0,y2+y0,sub)
  grades=np.abs(elev[yy,xx].astype(float)-elev[y2,x2].astype(float))/(10*leng)
  ok=grades<=threshold+1e-12
  n0=n0[ok];n1=nodes[y2[ok],x2[ok]]
  f.extend(n0);t.extend(n1);d.extend(leng[ok]*(1+grades[ok]/6) if weight else leng[ok]);edge_grade.extend(grades[ok])
 M=csr_matrix((np.r_[d,d],(np.r_[f,t],np.r_[t,f])),shape=(len(gy),len(gy)))
 return M,nodes,gy,gx
def trace(pred,src,target):
 if src==target:return [int(src)]
 if pred[target]<0:return None
 p=[int(target)]
 while p[-1]!=src:
  p.append(int(pred[p[-1]]))
  if p[-1]<0 or len(p)>len(pred):raise ValueError('broken path')
 return p[::-1]
def describe_route(path,y,x,elev,origin,sub,weights):
 py=y[path];px=x[path];yy=py+origin[0];xx=px+origin[1]
 lengths=gc(xx[:-1],yy[:-1],xx[1:],yy[1:],sub)
 heights=elev[py,px].astype(float);grades=np.abs(np.diff(heights))/(10*lengths)
 return dict(physical_grid_path_km=float(lengths.sum()),weighted_cost_proxy=float(weights),max_sample_edge_grade_pct=float(grades.max(initial=0)),native_cell_ids=[int((a//sub)*W+b//sub) for a,b in zip(yy,xx)],sample_yx_global=[[int(a),int(b)] for a,b in zip(yy,xx)],sample_subdivision=sub)
allout=[]; routeout=[]; grid_arrays={}
for cid,(ci,utarget,rtarget,K) in targets.items():
 m=atlas==ci; cy,cx=np.where(m); y0,y1,x0,x1=int(cy.min()),int(cy.max()+1),int(cx.min()),int(cx.max()+1)
 sl=(slice(y0,y1),slice(x0,x1));local=m[sl];ch,cw=local.shape
 raw=np.flatnonzero(m)
 urb=allocation(oldu.ravel()[raw],utarget);rur=allocation((oldp-oldu).ravel()[raw],rtarget)
 if p_grid is not None:
  check(cid+' candidate grid exact urban',np.array_equal(urb,p_grid['urban_population'].ravel()[raw]))
  check(cid+' candidate grid exact rural',np.array_equal(rur,p_grid['rural_population'].ravel()[raw]))
 check(cid+' candidate exact totals',urb.sum()==utarget and rur.sum()==rtarget)
 u=np.zeros(local.shape,np.int32);r=np.zeros(local.shape,np.int32);u[local]=urb;r[local]=rur
 check(cid+' no support creation',np.all((u[local]==0)|(oldu[sl][local]>0)) and np.all((r[local]==0)|((oldp-oldu)[sl][local]>0)))
 rawcomp,n=ndi.label(local); csize=np.bincount(rawcomp[local]); order=sorted(range(1,n+1),key=lambda x:(-csize[x],x)); cnum=np.zeros(n+1,np.int16)
 for rank,k in enumerate(order,1):cnum[k]=rank
 comp=cnum[rawcomp]
 if cid=='N08':
  z=np.load(args.r4); ry0,ry1,rx0,rx1=z['crop_native'];sub=int(z['subdivision'])
  ss=(slice((y0-ry0)*sub,(y1-ry0)*sub),slice((x0-rx0)*sub,(x1-rx0)*sub))
  fm=z['mask'][ss];elev=z['R4_height_m'][ss]
  check('N08 R4 mask exactly W71 coarse subdivided',np.array_equal(fm,np.repeat(np.repeat(local,sub,axis=0),sub,axis=1)))
  check('N08 R4 locks exact baseline at protected samples',np.array_equal(z['R4_height_m'][z['locked_mask']],z['baseline_repeated_m'][z['locked_mask']]))
  height_src='W104 N08 R4 local candidate 2x, not integrated; fine equal-area ~1.09 km² samples'
 else:
  sub=1;fm=local.copy();elev=h0[sl];height_src='W51 native terrain, unrefined for N10; W60 separate'
 wet=fields['water_overlay'][sl]>0
 fm=fm&~np.repeat(np.repeat(wet,sub,0),sub,1)
 origin=(y0*sub,x0*sub)
 M,node,ny,nx=graph(fm,elev,origin,sub,6.)
 ncomp,gcomp=connected_components(M,directed=False)
 cY=ny//sub;cX=nx//sub
 # coarse cells contain up to 4 fine nodes; rank representative by connectivity degree (not actual residential location)
 deg=np.diff(M.indptr)
 # canonical proxy sample for each coarse cell: highest degree, then low elevation, then lowest row-major
 rep=np.full(local.shape,-1,np.int32)
 samples={}
 for j,(a,b) in enumerate(zip(cY,cX)):samples.setdefault((int(a),int(b)),[]).append(j)
 for key,ls in samples.items():rep[key]=min(ls,key=lambda j:(-int(deg[j]),int(elev[ny[j],nx[j]]),int(j)))
 # place selection uses coarse hydrological/resource indicators from W65 / W71 + current terrain samples.
 ctx={k:fields[k][sl].astype(bool) for k in fields}
 water=ctx['waterbody_near']|ctx['drainage_near']
 localpop=ndi.uniform_filter(u.astype(float),size=9,mode='constant')*81
 height_rep=np.zeros(local.shape,float);relief=np.zeros(local.shape,float)
 for key,ls in samples.items():
  height_rep[key]=elev[ny[rep[key]],nx[rep[key]]]
  heights=[elev[ny[x],nx[x]] for x in ls];relief[key]=max(heights)-min(heights)
 # New sites choose from populated supported cells, safe medium, with a connected terrain sample. 
 static=np.log1p(localpop)+.55*np.log1p(u)+1.25*water+.4*ctx['coast_near']+.3*ctx['rainfed']-.65*ctx['water_limited']-height_rep/3000-relief/250
 hubs=[]
 old=[q for q in hubrows if q['country_id']==cid]
 for q in old:
  z=int(q['cell_id']);a,b=divmod(z,W);ly,lx=a-y0,b-x0
  check(q['hub_id']+' exact fixed cell belongs territory',local[ly,lx] and rep[ly,lx]>=0)
  # Existing site retains exact coordinate & ID. graph representative is only a fine-cell reference.
  hubs.append(dict(id=q['hub_id'],cell_id=z,y=ly,x=lx,node=int(rep[ly,lx]),name_ja=q['name_ja'] or None,existing=True,source=dict(q),placement_reason='fixed W73 ID and location preserved; graph sample inside same cell'))
 check(cid+' old hubs preserved count',len(hubs)==len(old))
 def distrows(hubs):return dijkstra(M,directed=False,indices=[q['node'] for q in hubs])
 def min_to_coarse(arr):
  # least reachable fine node in each coarse cell, explicitly a test proxy not within-cell commute evidence.
  out=np.full(local.shape,np.inf)
  np.minimum.at(out,(cY,cX),arr)
  return out
 alternatives=[]
 while len(hubs)<K:
  ds=distrows(hubs);near=min_to_coarse(ds.min(axis=0))
  # geometry separation independent from blocked graph
  ygrid,xgrid=np.indices(local.shape)
  direct=np.min(np.stack([gc(xgrid+x0,ygrid+y0,q['x']+x0,q['y']+y0) for q in hubs]),axis=0)
  eligible=local&(u>0)&(rep>=0)&~wet&(direct>= (10 if cid=='N08' else 20))
  if cid=='N08':eligible&=(comp==3)
  # Exclude singleton graph nodes. Score may still favor remote component; log uncertainty.
  degree=np.zeros(local.shape,np.int16);degree[rep>=0]=deg[rep[rep>=0]]
  eligible&=(degree>=1)
  sc=static+1.15*np.minimum(np.where(np.isfinite(near),near,180)/40,4)
  check(cid+' eligible additional hub',eligible.any())
  rank=np.argsort(-np.where(eligible,sc,-np.inf).ravel(),kind='stable')
  tops=[int(i) for i in rank[:10] if eligible.ravel()[i]]
  al=[]
  for z in tops:
   a,b=np.unravel_index(z,local.shape);al.append(dict(cell_id=int((a+y0)*W+b+x0),rank_score=float(sc[a,b]),urban_cell=int(u[a,b]),component=int(comp[a,b]),context_water=bool(water[a,b]),height_m=int(height_rep[a,b]),nearest_geodesic_km=float(direct[a,b])))
  alternatives.append({'selection_step':len(hubs)+1,'eligible_cells':int(eligible.sum()),'candidate_alternatives':al})
  a,b=np.unravel_index(tops[0],local.shape)
  nid=f"{cid}-W105-P{len(hubs)-len(old)+1:02}"
  hubs.append(dict(id=nid,cell_id=int((a+y0)*W+b+x0),y=int(a),x=int(b),node=int(rep[a,b]),existing=False,name_ja=None,source=None,placement_reason='third major island coverage candidate' if cid=='N08' else 'separated regional candidate based on local population, water context, relief and network-distance score'))
 # Site evidence. Source country IDs and names remain unchanged.
 for q in hubs:
  a,b=q['y'],q['x'];f=q['node'];samp_y,samp_x=int(ny[f]),int(nx[f])
  lo,la=lonlat(y0+a,x0+b)
  q.update(longitude=round(float(np.degrees(lo)),6),latitude=round(float(np.degrees(la)),6),land_component_rank=int(comp[a,b]),land_component_cells=int(csize[order[comp[a,b]-1]]),sample_yx_global=[origin[0]+samp_y,origin[1]+samp_x],sample_subdivision=sub,sample_height_m=int(elev[samp_y,samp_x]),W51_or_W71_native_height_m=int(h[sl][a,b]),W60_native_height_m=int(h60[sl][a,b]),water_overlay=bool(wet[a,b]),waterbody_near=bool(ctx['waterbody_near'][a,b]),drainage_near=bool(ctx['drainage_near'][a,b]),rainfed=bool(ctx['rainfed'][a,b]),water_limited=bool(ctx['water_limited'][a,b]),coast_near=bool(ctx['coast_near'][a,b]),candidate_urban_population_cell=int(u[a,b]),candidate_rural_population_cell=int(r[a,b]),network_node_degree=int(deg[f]),network_component_6_pct=int(gcomp[f]),formal_adoption=False,actual_service_capacity=None,actual_water_supply=None)
  if q['existing']:
   check(q['id']+' fixed coordinate exact',abs(q['longitude']-float(q['source']['longitude']))<=1e-6 and abs(q['latitude']-float(q['source']['latitude']))<=1e-6)
  else:check(q['id']+' unique new candidate ID and cell',q['id'] not in {z['hub_id'] for z in hubrows} and len([z for z in hubs if z['cell_id']==q['cell_id']])==1)
 if cid=='N08':check('N08 new third island hub',len(hubs)==4 and hubs[-1]['land_component_rank']==3 and all(q['land_component_rank']!=3 for q in hubs[:-1]))
 # Assign catchments with threshold sensitivity and prior geometric comparison; preserve counts, no forced unconnected allocation.
 summaries=[]; arrays={}; representative={}
 for th in [3.,6.,12.]:
  G,nd,Y,X=graph(fm,elev,origin,sub,th)
  # node numbering same mask, all graph scenarios preserve anchor node/sample.
  check(cid+f' node map unchanged {th}',np.array_equal(nd,node))
  D,prev=dijkstra(G,directed=False,indices=[q['node'] for q in hubs],return_predecessors=True)
  dist=np.stack([min_to_coarse(dd) for dd in D]);reach=np.isfinite(dist).any(axis=0)
  assignment=np.where(local & reach,dist.argmin(axis=0)+1,0).astype(np.uint8)
  # zero outside and unresolved no artificial overseas links.
  arrmin=dist.min(axis=0); arrmin[~np.isfinite(arrmin)]=np.nan
  # count coarse cells with differing possible nearest hub among reachable constituent samples
  fine_assign=np.where(np.isfinite(D).any(axis=0),D.argmin(axis=0)+1,0)
  mixed=0;partial=0;mixu=0;partu=0
  for key,ls in samples.items():
   choices=set(int(fine_assign[i]) for i in ls)
   if len(choices-{0})>1:mixed+=1;mixu+=int(u[key])
   if 0 in choices and len(choices)>1:partial+=1;partu+=int(u[key])
  check(cid+f' no catchment crosses sea or components {th}',all(np.all(comp[assignment==i+1]==q['land_component_rank']) for i,q in enumerate(hubs)))
  check(cid+f' all anchor sites assigned to own hub {th}', all(assignment[q['y'],q['x']]==i+1 for i,q in enumerate(hubs)))
  sums=[]
  for i,q in enumerate(hubs):
   inside=assignment==i+1
   sums.append(dict(id=q['id'],urban_population=int(u[inside].sum()),rural_population=int(r[inside].sum()),cell_count=int(inside.sum()),weighted_path_p50_km=float(np.nanmedian(arrmin[inside])) if inside.any() else None,weighted_path_p95_km=float(np.nanquantile(arrmin[inside],.95)) if inside.any() else None))
  unc=local&(assignment==0)
  unserved=dict(urban_population=int(u[unc].sum()),rural_population=int(r[unc].sum()),cell_count=int(unc.sum()))
  check(cid+f' exact population accounting {th}',sum(x['urban_population'] for x in sums)+unserved['urban_population']==utarget and sum(x['rural_population'] for x in sums)+unserved['rural_population']==rtarget)
  summaries.append(dict(max_sample_edge_grade_pct=th,hubs=sums,unassigned=unserved,connected_graph_components=int(connected_components(G,directed=False,return_labels=False)),ambiguous_nearest_hub_coarse_cells=mixed,ambiguous_nearest_urban=mixu,partial_reachable_coarse_cells=partial,partial_reachable_urban=partu,actual_travel_verified=False))
  arrays[f'catchment_grade{int(th)}']=assignment
  arrays[f'weighted_cost_grade{int(th)}_km']=arrmin.astype(np.float32)
  if th==6.:
   for i,q in enumerate(hubs):
    for j in range(i+1,len(hubs)):
     v=hubs[j];distance=D[i,v['node']]
     rr=dict(country_id=cid,from_hub=q['id'],to_hub=v['id'],network='land-only same territory grade6 diagnostic',actual_route_verified=False,actual_capacity=None,actual_service=None)
     if np.isfinite(distance):
      path=trace(prev[i],q['node'],v['node'])
      rr.update(status='conditional_grid_path',**describe_route(path,Y,X,elev,origin,sub,distance))
      check(cid+q['id']+v['id']+' path land-only',all(atlas.ravel()[z]==ci for z in rr['native_cell_ids']))
      check(cid+q['id']+v['id']+' path max grade threshold',rr['max_sample_edge_grade_pct']<=6.+1e-9)
     else:rr.update(status='unconnected_in_land_graph')
     routeout.append(rr)
 # preserve each component not served for N08 island proof
 comps=[]
 for k in range(1,n+1):
  mm=comp==k
  comps.append(dict(rank=k,land_cells=int(mm.sum()),area_km2=float(mm.sum()*CELL_A),urban_population=int(u[mm].sum()),rural_population=int(r[mm].sum()),hubs=[q['id'] for q in hubs if q['land_component_rank']==k],grade6_unassigned_urban=int(u[mm&(arrays['catchment_grade6']==0)].sum())))
 allout.append(dict(country_id=cid,native_crop=[y0,y1,x0,x1],native_cell_area_km2=CELL_A,fine_sample_subdivision=sub,height_source=height_src,urban_population_target=utarget,rural_population_target=rtarget,existing_hubs=len(old),proposal_hubs=K-len(old),existing_hub_reference_ids=[q['hub_id'] for q in old],land_components=comps,hubs=hubs,selection_alternatives=alternatives,catchment_comparison=summaries,actual_settlements_generated=0,actual_transport_verified=0))
 grid_arrays.update({cid+'_'+k:v for k,v in dict(urban_population=u,rural_population=r,landmask=local,land_component=comp,water_overlay=wet,height_reference_native=h[sl],height_sample=elev,**arrays).items()})
 # Existing W85 corridor candidates separate source references; no reclassification as actual roads.
 for mode,file in [('road','road-corridors'),('sea','sea-corridors'),('rail','rail-corridor-candidates'),('air','air-link-candidates')]:
  src=json.loads((T/f'world-transport-r01/{file}.json').read_text())
  ids={q['id'] for q in hubs if q['existing']}
  for rr in src:
   if rr['from_hub'] in ids or rr['to_hub'] in ids:
    routeout.append(dict(country_id=cid,id=rr['id'],from_hub=rr['from_hub'],to_hub=rr['to_hub'],network='W85 preserved reference '+mode,status='prior candidate not validated by new path',old_reference=rr,actual_route_verified=False,actual_capacity=None))
 # Add a new conditional coast link for third island only after land connector + ocean graph validation. Never include in catchments.
 if cid=='N08':
  # Native island patch contains actual land/ocean masks; use port pairs coastal cardinal cells nearest accessible new and old hub.
  # Fine graph anchor path to native coastal cell with lowest weighted cost + offshore path length proxy.
  ocean=ip['oceanmask'].astype(bool);py0,py1,px0,px1=ip['crop'];at=atlas[py0:py1,px0:px1]
  # ocean nodes over crop; exact 4-neighbor path (land and country boundaries forbidden for ocean leg)
  O,ond,oy,ox=graph(ocean,ip['height_m']*0,(py0,px0),1,100.,weight=False)
  loc=np.arange(local.size).reshape(local.shape)
  D,Pv=dijkstra(M,directed=False,indices=[q['node'] for q in hubs],return_predecessors=True)
  def port_candidates(hidx):
   dd=D[hidx]
   cand=[]
   for key,ls in samples.items():
    a,b=key
    if not np.isfinite(dd[ls]).any():continue
    chosen=min(ls,key=lambda k:(dd[k],k));cd=dd[chosen]
    py,px=y0+a-py0,x0+b-px0
    for da,db in [(1,0),(-1,0),(0,1),(0,-1)]:
     ya,xa=py+da,px+db
     if 0<=ya<ocean.shape[0] and 0<=xa<ocean.shape[1] and ocean[ya,xa]:
      cand.append((float(cd),int(ya),int(xa),int(chosen),int((py+py0)*W+px+px0)))
   return sorted(cand)
  newest=len(hubs)-1
  acand=port_candidates(newest)
  # candidate ocean interface comparison: retain low land-connector cost and facing shore
  # alternatives, plus coast-sampled interfaces (not exhaustive port optimization).
  def shortlist(cands,other_hub,limit=55):
   uniq={}
   for x in cands:
    k=(x[1],x[2]);uniq.setdefault(k,x)
   xs=list(uniq.values())
   direct=[float(gc(x[2]+px0,x[1]+py0,hubs[other_hub]['x']+x0,hubs[other_hub]['y']+y0)) for x in xs]
   pick=sorted(range(len(xs)),key=lambda i:(xs[i][0],xs[i][1],xs[i][2]))[:limit]
   pick+=sorted(range(len(xs)),key=lambda i:(direct[i],xs[i][0]))[:limit]
   pick+=sorted(range(len(xs)),key=lambda i:(xs[i][0]+direct[i],xs[i][1],xs[i][2]))[:limit]
   return [xs[i] for i in dict.fromkeys(pick)]
  best=None
  for j in range(newest):
   if hubs[j]['land_component_rank']==3:continue
   aports=shortlist(acand,j)
   bports=shortlist(port_candidates(j),newest)
   if not aports or not bports:continue
   ksrc=[int(ond[a[1],a[2]]) for a in aports]
   Dsea,Psea=dijkstra(O,directed=False,indices=ksrc,return_predecessors=True)
   for ia,a in enumerate(aports):
    for b in bports:
     nb=int(ond[b[1],b[2]]);val=Dsea[ia,nb]+a[0]+b[0]
     if np.isfinite(val) and (best is None or val<best[0]):best=(float(val),j,a,b,ia,Dsea[ia,nb],Psea[ia].copy())
  if best:
   val,j,a,b,ia,dk,pr=best
   path=trace(pr,int(ond[a[1],a[2]]),int(ond[b[1],b[2]]))
   oa=[int((oy[k]+py0)*W+ox[k]+px0) for k in path]
   check('N08 proposed ferry sampled water-only',all(ocean[divmod(z,W)[0]-py0,divmod(z,W)[1]-px0] for z in oa))
   p1=trace(Pv[newest],hubs[newest]['node'],a[3]);p2=trace(Pv[j],hubs[j]['node'],b[3])
   routeout.append(dict(country_id='N08',from_hub=hubs[newest]['id'],to_hub=hubs[j]['id'],network='conditional ferry interface design (not catchment connection)',status='sampled sea-only route between adjacent water cells, candidate land connectors; sea depth/port/berth/permit/operation UNKNOWN',from_port_native_land_cell=a[4],to_port_native_land_cell=b[4],ocean_path_native_cells=oa,sea_grid_path_km=float(dk),from_land_connector=describe_route(p1,ny,nx,elev,origin,sub,a[0]),to_land_connector=describe_route(p2,ny,nx,elev,origin,sub,b[0]),actual_route_verified=False,actual_capacity=None,actual_port_exists=False,actual_service=None,used_in_catchment=False))
  else:routeout.append(dict(country_id='N08',from_hub=hubs[newest]['id'],network='conditional ferry comparison',status='no candidate interface pair in current crop',actual_route_verified=False,used_in_catchment=False))
doc=dict(version='WORLD105-urban-r01',status='new hub/catchment design candidate; no city construction or network deployment',population_source='W104 screened country exact targets + proportional legacy W73 urban and old rural same cell support; independent exact comparison with W105 population candidate if present',population_candidate_file_compared=p_grid is not None,source_manifest={str(x):{'sha256':sha(x),'git_blob_local':gitblob(x)} for x in [A/'effective-atlas.npz',A/'atlas.npz',A/'nature-patch.npz',A/'island-patch.npz',A/'population-legacy.npz',A/'urban-legacy.npz',args.r4,N/'world-elevation-r01/elevation-candidate.npz',N/'world-water-terrain-r01/elevation-candidate.npz',N/'world-resources-r01/resources-candidate.npz',T/'world-cities-r01/urban-centers.tsv']},countries=allout,routes=routeout,formal_adoption=False,world_runtime_changed=False)
(P/'local-hubs-for-global.json').write_text(json.dumps([dict(country_id=c['country_id'],hub_id=q['id'],cell_id=q['cell_id']) for c in allout for q in c['hubs'] if not q['existing']],indent=2)+'\n')
(P/'urban-review.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
np.savez_compressed(P/'urban-grid-candidate.npz',**grid_arrays)
(P/'validation.json').write_text(json.dumps(dict(scope='terrain grid, inherited ID, new candidate site and allocation/catchments only',checks=checks,check_count=len(checks),failed=sum(not x['pass_'] for x in checks),actual_capacity_tests=0,actual_transport_tests=0,urban_grid_npz_sha256=sha(P/'urban-grid-candidate.npz')),indent=2)+'\n')
print('checks',len(checks),'failed',sum(not q['pass_'] for q in checks))
for c in allout:
 print(c['country_id'],[(q['id'],q['cell_id'],q['longitude'],q['latitude'],q['land_component_rank'],q['sample_height_m']) for q in c['hubs']]);print(c['catchment_comparison'][1])
