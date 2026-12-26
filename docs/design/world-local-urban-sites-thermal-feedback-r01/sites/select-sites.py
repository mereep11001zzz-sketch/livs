import argparse,hashlib,json,pathlib,numpy as np
from scipy.ndimage import maximum_filter,minimum_filter
from scipy.spatial import cKDTree
ap=argparse.ArgumentParser();ap.add_argument('--base',required=True);ap.add_argument('--owner',required=True);ap.add_argument('--hubs',required=True);ap.add_argument('--catchment',required=True);ap.add_argument('--population',required=True);ap.add_argument('--road',required=True);ap.add_argument('--sea-route',required=True);ap.add_argument('--terminals',default=None);args=ap.parse_args()
P=pathlib.Path(args.base);H,W=1500,3000;R=1250.;N=H*W
# exact native files, flexible names only for reconstruction conventions.
def file(*names):
 for n in names:
  q=P/n
  if q.exists():return q
 raise FileNotFoundError(names)
def arr(dtype,*names):return np.fromfile(file(*names),dtype).reshape(H,W)
K=arr('i2','K5-z.bin','K5.bin');F=arr('i2','F-z.bin','F.bin');HS=arr('i2','Hstrict-z.bin','Hstrict.bin');L=arr('u1','D-land.bin','land.bin').astype(bool);sea=arr('u1','D-sea.bin','sea.bin').astype(bool)
sha=lambda a:hashlib.sha256(a.tobytes()).hexdigest();sha_file=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
assert sha(K)=='238cb9e2882a2feaa06c53fcf885c29c79fdea224fc66924c4414d3dc3fd6cc0'
assert sha(HS)=='64e08bc5b05b51e262c385ea3af12655a89b7a9f75535d4640cfc85a810bbf0b'
assert sha(F)=='f52c5c7be8364dc55d39e0546978bd95a2866f2b2a3ed937e616eb9e54ad01e7'
assert L.sum()==1664541 and np.array_equal(K[~L],HS[~L])
own=np.load(args.owner)['territorial_index_candidate'];C=np.load(args.catchment)['new_hub_index'];pp=np.load(args.population);U=pp['urban_population'];Rural=pp['rural_population']
hubs=json.load(open(args.hubs));oldrows={x['hub_id']:x for x in json.load(open('hub-candidate-ledger.json'))};assert len(hubs)==397==len(oldrows)
ids=np.array([x['cell_id'] for x in hubs]);assert len(set(ids))==397 and np.all(L.ravel()[ids]);assert np.array_equal(C.ravel()[ids],np.array([x['map_index'] for x in hubs]))
hubmask=np.zeros_like(L);hubmask.ravel()[ids]=True
def xyz(r,c):
 a=(c+.5)*2*np.pi/W-np.pi;b=np.arcsin(1-2*(r+.5)/H);return np.stack([np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)],axis=-1)
def dist(r,c,rr,cc):return 2*R*np.arcsin(np.minimum(1,np.linalg.norm(xyz(r,c)-xyz(rr,cc),axis=-1)/2))
def loc(i):
 r,c=divmod(int(i),W);return [(c+.5)*360/W-180,float(np.degrees(np.arcsin(1-2*(r+.5)/H)))]
# native terrain local relief and same-owner 4-neighbor minimum grade.
def min_exit(Z):
 grade=np.full(Z.shape,np.inf,'f4');r0,c0=np.where(L)
 for dr,dc in [(1,0),(-1,0),(0,1),(0,-1)]:
  rr=r0+dr;cc=(c0+dc)%W;ok=(rr>=0)&(rr<H);r,c,rr,cc=r0[ok],c0[ok],rr[ok],cc[ok];ok=L[rr,cc]&(own[r,c]==own[rr,cc]);r,c,rr,cc=r[ok],c[ok],rr[ok],cc[ok];d=dist(r,c,rr,cc)*1000;g=abs(Z[r,c].astype(int)-Z[rr,cc])/d*100;grade[r,c]=np.minimum(grade[r,c],g)
 return grade
gK=min_exit(K);gH=min_exit(HS)
maxK=maximum_filter(np.where(L,K,-32768),size=3,mode=('nearest','wrap'));minK=minimum_filter(np.where(L,K,32767),size=3,mode=('nearest','wrap'));relief=maxK.astype(int)-minK
maxH=maximum_filter(np.where(L,HS,-32768),size=3,mode=('nearest','wrap'));minH=minimum_filter(np.where(L,HS,32767),size=3,mode=('nearest','wrap'));reliefH=maxH.astype(int)-minH
# true ocean-adjacent native land; cardinal to avoid isolated diagonals.
shore=np.zeros_like(L)
for dc in [-1,1]:shore|=L&np.roll(sea,dc,axis=1)
shore[1:]|=L[1:]&sea[:-1];shore[:-1]|=L[:-1]&sea[1:]
sr,sc=np.where(shore);shore_tree=cKDTree(xyz(sr,sc))
road=json.load(open(args.road));sea_routes=json.load(open(args.sea_route))
sea_hubs=set(x[k] for x in sea_routes for k in ['from_hub','to_hub'])
road_cells=set()
for q in road:
 path=q['path_turn_cells']
 for a,b in zip(path,path[1:]):
  r,c=divmod(a,W);rr,cc=divmod(b,W);dc=(cc-c+W//2)%W-W//2;dr=rr-r
  assert not (dr and dc)
  for j in range(max(abs(dc),abs(dr))+1):
   road_cells.add((r+j*np.sign(dr))*W+(c+j*np.sign(dc))%W)
roadcells=np.array(sorted(road_cells));roadcells=roadcells[L.ravel()[roadcells]]
road_owners={int(v):roadcells[own.ravel()[roadcells]==v] for v in np.unique(own.ravel()[roadcells])}
def safe(v):return float(v) if np.isfinite(v) else None
def point(i,orig,roadtree):
 r,c=divmod(int(i),W);ro,co=divmod(int(orig),W);ch=shore_tree.query(xyz(r,c))[0];km=2*R*np.arcsin(min(1,ch/2));rd=None if roadtree is None else float(2*R*np.arcsin(min(1,roadtree.query(xyz(r,c))[0]/2)))
 return {'cell_id':int(i),'lon_lat':loc(i),'distance_km':float(dist(ro,co,r,c)),'owner_index':int(own[r,c]),'catchment_index':int(C[r,c]),'K5_height_m':int(K[r,c]),'F_height_m':int(F[r,c]),'Hstrict_height_m':int(HS[r,c]),'K5_min_same_owner_exit_pct':safe(gK[r,c]),'Hstrict_min_same_owner_exit_pct':safe(gH[r,c]),'K5_3x3_relief_m':int(relief[r,c]),'Hstrict_3x3_relief_m':int(reliefH[r,c]),'urban_at_cell':int(U[r,c]),'rural_at_cell':int(Rural[r,c]),'distance_true_shore_km':float(km),'true_shore_adjacent':bool(shore[r,c]),'road_node_distance_km':rd}
# Focus union; isolated retained separately, not relocation.
out=[];focus=[]
for h in hubs:
 x=oldrows[h['hub_id']];old=i=h['cell_id'];r,c=divmod(i,W);delta=abs(x['Hstrict']['delta_K5_m']);coast_conf=x['coast_hint'] and delta>0;blocked=x['Hstrict']['min_any_land_exit_pct'] is not None and x['Hstrict']['min_any_land_exit_pct']>12
 if not(delta>=500 or coast_conf or blocked):continue
 focus.append(h['hub_id']);v=int(own[r,c]);ci=h['map_index'];rids=road_owners.get(v,[]);rt=None if len(rids)==0 else cKDTree(xyz(*np.divmod(rids,W)))
 allids=np.flatnonzero((L&(own==v)&(C==ci)).ravel());ar,ac=np.divmod(allids,W);dd=dist(r,c,ar,ac)
 # exclude existing hub cells, 2-cell neighborhood of old anchored hole; no old anchors accepted as alternative.
 dr=abs(ar-r);dc=abs((ac-c+W//2)%W-W//2);outside=(np.maximum(dr,dc)>2)&~hubmask.ravel()[allids];q=outside&(dd<=40)
 pool=allids[q];ar,ac=np.divmod(pool,W);dd=dd[q]
 if len(pool):
  rd=np.full(len(pool),np.inf) if rt is None else 2*R*np.arcsin(np.minimum(1,rt.query(xyz(ar,ac))[0]/2))
 else:rd=np.array([])
 # Existing urban occupied cell and natural geometry constraints. 12% maximum exit, ≤300m 3x3 relief.
 # Source agreement is a diagnostic, not absolute gate (F and K5 use different geological assumptions).
 valid=(U.ravel()[pool]>0)&(gK.ravel()[pool]<=12)&(relief.ravel()[pool]<=300)&((rd<=10) if rt is not None else True)
 # same broader catchment population remains immutable, no destruction nor reallocation.
 totalU=int(U.ravel()[allids].sum());totalR=int(Rural.ravel()[allids].sum())
 row={'hub_id':h['hub_id'],'country_id':h['country_id'],'focus_reasons':[k for k,b in [('height_delta>=500',delta>=500),('changed_coast_hint',coast_conf),('Hstrict_exit_gt12',blocked)] if b],'old_point':point(i,i,rt),'coast_hint':bool(x['coast_hint']),'existing_sea_route_role':h['hub_id'] in sea_hubs,'existing_urban_population_same_territory_catchment':totalU,'existing_rural_population_same_territory_catchment':totalR,'old_catchment_report_urban':h['land_connected_catchment_urban'],'radii':[]}
 for bound in [10,20,40]:
  lim=dd<=bound;eligible=np.flatnonzero(valid&lim)
  # Minimum disruption objective: first prefer ≤6% grade; then nearest occupied valid location, road distance, source difference; deterministic native ID final.
  key=lambda j:(gK.ravel()[pool[j]]>6,float(dd[j]),float(rd[j]),abs(int(F.ravel()[pool[j]])-int(K.ravel()[pool[j]])),int(pool[j]))
  rank=sorted(eligible,key=key);best=rank[:3]
  # separate candidate for true port role: shore LAND within radius, same catchment/territory, no other hub, <=300m and local exit <=12%, independent of urban occupation.
  terminal=None
  if row['coast_hint'] or row['existing_sea_route_role']:
   tt=np.flatnonzero(lim&shore.ravel()[pool]&(K.ravel()[pool]<=300)&(gK.ravel()[pool]<=12))
   if len(tt):
    term=min(tt,key=lambda j:(float(dd[j]),float(rd[j]),int(pool[j])));terminal=point(pool[term],i,rt)
  choices=[point(pool[j],i,rt) for j in best]
  if terminal is not None and choices:
   # Do not choose identical center/terminal cell. Find alternate terminal if nearest equals top center.
   if terminal['cell_id']==choices[0]['cell_id']:
    alt=[j for j in tt if int(pool[j])!=choices[0]['cell_id']]
    terminal=point(pool[min(alt,key=lambda j:(float(dd[j]),float(rd[j]),int(pool[j])))],i,rt) if alt else None
  row['radii'].append({'radius_km':bound,'land_same_territory_catchment_nonhub_pool':int(lim.sum()),'urban_occupied_pool':int((lim&(U.ravel()[pool]>0)).sum()),'eligible_centers':len(eligible),'candidate_centers':choices,'shore_terminal_candidate':terminal,'road_proxy_unavailable':rt is None})
 out.append(row)
# No adoption, old unaffected IDs untouched; candidate lists disjoint same catchment.
summary={'status':'site sensitivity alternatives only; no moved population or adopted hubs','hubs_total':397,'focus_count':len(out),'unchanged_not_in_scope':397-len(out),'scope_ids':focus,'land_count':int(L.sum()),'population_original_totals':[int(U.sum()),int(Rural.sum())],'road_nodes':len(roadcells),'input_sha256':{k:sha_file(v) for k,v in vars(args).items() if k!='base' and v is not None},'decoded_native_sha256':{'K5':sha(K),'F':sha(F),'Hstrict':sha(HS),'owner':sha(own),'catchment':sha(C),'urban':sha(U),'rural':sha(Rural)},'by_radius':{}}
for j,b in enumerate([10,20,40]):summary['by_radius'][str(b)]={'hubs_with_eligible_center':sum(x['radii'][j]['eligible_centers']>0 for x in out),'hubs_with_true_shore_terminal':sum(x['radii'][j]['shore_terminal_candidate'] is not None for x in out),'coast_or_sea_role_total':sum(x['coast_hint'] or x['existing_sea_route_role'] for x in out),'total_eligible_centers':sum(x['radii'][j]['eligible_centers'] for x in out)}
# same smallest feasible radius first, no global arbitrary movement; candidate only.
for x in out:
 x['preferred_min_radius_candidate']=next(({'radius_km':r['radius_km'],'center':r['candidate_centers'][0],'terminal':r['shore_terminal_candidate']} for r in x['radii'] if r['candidate_centers']),None)
pathlib.Path('site-candidate-ledger.json').write_text(json.dumps(out,indent=2));pathlib.Path('site-summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
