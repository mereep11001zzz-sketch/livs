import numpy as np,csv,json,math,hashlib,collections as C,struct
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from pathlib import Path
p=Path(__file__).resolve().parent;b=p.parent;old=b/'livs-ancient-regions-r01';geo=b/'livs-history-society-r05';r2=b/'livs-founding-history-r02'
used=set()
def tab(f,sep='\t'):
 used.add(f);return list(csv.DictReader(f.read_text(encoding='utf-8-sig').splitlines(),delimiter=sep))
def idx(rs,k):assert len(rs)==len({x[k] for x in rs});return {x[k]:x for x in rs}
def save(f,rows):
 assert rows
 with (p/f).open('w',encoding='utf-8',newline='') as z:
  wr=csv.DictWriter(z,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');wr.writeheader();wr.writerows(rows)
def dump(f,x):(p/f).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def js(f):used.add(f);return json.loads(f.read_text())
def npz(f):used.add(f);return np.load(f)
def raw(f,dtype):used.add(f);return np.fromfile(f,dtype).reshape(1500,3000)
base=p/'terrain-base'
h=raw(base/'Hstrict-z.bin','<i2');land=raw(base/'D-land.bin','u1').astype(bool);sea=raw(base/'D-sea.bin','u1').astype(bool);out=raw(base/'Hstrict-out.bin','<i4');acc=raw(base/'Hstrict-acc.bin','<i4');nxt=raw(base/'Hstrict-next.bin','<i4')
H,W=h.shape;N=H*W;R=1250;K=4*math.pi*R*R/N
terrain=npz(geo/'geo-source/territory.npz');a=terrain['territorial_index_candidate'];assert np.array_equal(land,terrain['physical_land_candidate']);assert np.array_equal(sea,npz(geo/'geo-source/combined-land-topology.npz')['largest_ocean_4near'])
oldz=npz(old/'geo-source/elevation-candidate.npz');oldland=oldz['landmask'];oldh=oldz['height_m'];oldr=npz(old/'routed/watershed-candidate.npz');oldo=oldr['outlet_id'];oldacc=oldr['accum_cells']
common=oldland&land;newland=land&~oldland;lost=oldland&~land
g=idx(tab(geo/'geo-177-crosswalk.tsv'),'country_id');ind=idx(tab(geo/'all-177-index.tsv'),'country_id');cond=idx(tab(b/'livs-country-specific-r01/source/conditions.csv',','),'country_id');clim=idx(tab(b/'livs-country-specific-r01/source/climate-access.csv',','),'country_id')
r=idx(tab(b/'livs-world-chronology-r02/regional-ledger.tsv'),'id');nidx={int(v['stable_grid_index']):k for k,v in g.items()}
# exact global physical components with longitude wrapping (labels local only)
labels,n=ndi.label(land);pa=np.arange(n+1)
def root(k):
 while pa[k]!=k:pa[k]=pa[pa[k]];k=pa[k]
 return k
for x,y in zip(labels[:,0],labels[:,-1]):
 if x and y:pa[root(x)]=root(y)
labels=np.array([root(k) for k in range(n+1)])[labels];component_sizes=C.Counter(labels[land].tolist());assert len(component_sizes)==133
lat=np.arcsin(1-2*(np.arange(H)+.5)/H);lon=(np.arange(W)+.5)*2*np.pi/W-np.pi
ew=2*R*np.arcsin(np.cos(lat)*math.sin(math.pi/W));ns=R*np.abs(np.diff(lat))
maxgrade=np.zeros((H,W),np.float32);nbcount=np.zeros((H,W),np.uint8);coast=np.zeros((H,W),bool);adjacc=np.zeros((H,W),np.int32)
for shift,axis,metric in [(1,1,ew[:,None]),(-1,1,ew[:,None]),(1,0,np.r_[1,ns][:,None]),(-1,0,np.r_[ns,1][:,None])]:
 onn=land&np.roll(land,shift,axis);co=land&np.roll(sea,shift,axis)
 if axis==0:
  if shift==1:onn[0]=False;co[0]=False
  else:onn[-1]=False;co[-1]=False
 grade=np.abs(h.astype(np.float32)-np.roll(h,shift,axis).astype(np.float32))/(metric*1000)
 maxgrade[onn]=np.maximum(maxgrade[onn],grade[onn]);nbcount[onn]+=1;coast|=co
 same=onn&(out==np.roll(out,shift,axis));adjacc[same]=np.maximum(adjacc[same],np.roll(acc,shift,axis)[same])
screen=land&(h>0)&(nbcount>=1)&(maxgrade<=.06)
screen2=land&(h>0)&(nbcount>=1)&(maxgrade<=.02)
screen12=land&(h>0)&(nbcount>=1)&(maxgrade<=.12)
port=coast&screen&(h<=100)
def coord(i):y,x=divmod(int(i),W);return (round(math.degrees(lon[x]),5),round(math.degrees(lat[y]),5))
def cell(lo,la):return min(H-1,max(0,int((1-math.sin(math.radians(la)))*750)))*W+int((lo+180)*W/360)%W
def vectors(cells):
 y,x=np.divmod(cells,W);return np.stack([np.cos(lat[y])*np.cos(lon[x]),np.cos(lat[y])*np.sin(lon[x]),np.sin(lat[y])],axis=1)
def dist(i,ii):
 a1=vectors(np.array([i]))[0];b1=vectors(ii);return 2*R*np.arcsin(np.minimum(1,np.linalg.norm(b1-a1,axis=1)/2))
def nearest(a1,b1):
 t=cKDTree(vectors(b1));ds,j=t.query(vectors(a1),k=1);ii=int(np.argmin(ds));return int(a1[ii]),int(b1[j[ii]]),float(2*R*np.arcsin(min(1,ds[ii]/2)))
def ocean_neighbors(i):
 y,x=divmod(int(i),W);options=[y*W+(x+1)%W,y*W+(x-1)%W]+([i-W] if y else [])+([i+W] if y<H-1 else []);return [int(q) for q in options if sea.ravel()[q]]
# Country-wide direct match to earlier derived Hstrict counts.
country_rows=[];specific=[];sites=[];site_ids={};names={'P143':('ミルハーン','山浜給水・市場拠点','沿岸荷扱い候補'),'P144':('ザルミーア','都市水供給・商工拠点','沿岸物流候補'),'P145':('アズレフ','小規模行政・貯留拠点','沿岸市場候補'),'P146':('ハディール','生活・共同設備拠点','沿岸連絡候補'),'P147':('ミルダラ','内陸水利・市場拠点','内陸交流拠点')}
for k,c in sorted(nidx.items()):
 m=a==k;ids=np.flatnonzero(m.ravel());n6=int(screen.ravel()[ids].sum());n2=int(screen2.ravel()[ids].sum());n12=int(screen12.ravel()[ids].sum());nc=int(coast.ravel()[ids].sum());na=int((acc.ravel()[ids]>=100).sum());dh=h.ravel()[ids].astype(float);med=float(np.median(dh));p95=float(np.percentile(dh,95))
 oldids=ids[common.ravel()[ids]];oldcount=len(oldids);oldid=C.Counter(oldo.ravel()[oldids].tolist());newid=C.Counter(out.ravel()[ids].tolist())
 q=cond[c];match=n6==int(q['Hstrict_screen6_cells']) and n2==int(q['Hstrict_screen2_cells']) and n12==int(q['Hstrict_screen12_cells']) and nc==int(q['Hstrict_coastal_cells']) and na==int(q['Hstrict_acc100_cells']) and abs(med-float(q['Hstrict_median_height_m']))<.051 and abs(p95-float(q['Hstrict_p95_height_m']))<.051
 country_rows.append(dict(country_id=c,name=g[c]['LIVS_name'],current_cells=len(ids),W60_common_cells=oldcount,newly_covered_cells=len(ids)-oldcount,old_outlet_count=len(oldid),Hstrict_outlet_count=len(newid),current_median_height_m=med,current_p95_height_m=round(p95,2),screen2_cells=n2,screen6_cells=n6,screen12_cells=n12,coastal_cells=nc,current_acc100_cells=na,prior_profile_counts_and_heights_match=match,actual_water_supply=False))
 if c not in names:continue
 q6=ids[screen.ravel()[ids]];assert len(q6)==n6
 # capital option: within largest actual own land component; low gradient, representative centroid, with a separate runoff score.
 components=C.Counter(labels.ravel()[q6].tolist());big=components.most_common(1)[0][0];cand=q6[labels.ravel()[q6]==big]
 v=vectors(cand);mean=v.mean(0);central=np.linalg.norm(v-mean,axis=1)*R;grade=maxgrade.ravel()[cand];height=h.ravel()[cand];score=central+150*grade+height/200
 central_i=int(cand[np.argmin(score)])
 # candidate economic/water investigation distinct from capital, prefer high neighbor accumulation on flat land, never claim potable water or river.
 cand2=q6[(dist(central_i,q6)>=3)&(acc.ravel()[q6]<1000)]
 if not len(cand2):cand2=q6[q6!=central_i]
 secondary=int(cand2[np.argmax(adjacc.ravel()[cand2])]) if len(cand2) else -1
 coastcells=q6[port.ravel()[q6]]
 if len(coastcells):
  # nearest accessible-by-geometric distance coastal interface; actual land road/port separate.
  portsame=coastcells[labels.ravel()[coastcells]==labels.ravel()[central_i]]; pool=portsame if len(portsame) else coastcells
  ps=dist(central_i,pool)+100*maxgrade.ravel()[pool]+h.ravel()[pool]/10;port_i=int(pool[np.argmin(ps)])
 else:port_i=-1
 site_ids[c]=(central_i,secondary,port_i)
 for j,role,name in [(central_i,'government_seat_candidate',names[c][0]),(secondary,'regional_water_market_candidate',names[c][1]),(port_i,'coast_interface_candidate',names[c][2])]:
  if j<0:continue
  la,lo=coord(j);sites.append(dict(country_id=c,site_id=f'{c}-R01-{role}',name=name,role=role,cell_id=j,longitude=la,latitude=lo,height_m=int(h.ravel()[j]),max_coarse_grade=round(float(maxgrade.ravel()[j]),7),accum_cells=int(acc.ravel()[j]),adjacent_flow_proxy=int(adjacc.ravel()[j]),coastal=bool(coast.ravel()[j]),land_component=int(labels.ravel()[j]),from_capital_proxy_km=round(float(dist(central_i,np.array([j]))[0]),3),actual_facility=False,actual_water=False,actual_capital_adopted=False))
 specific.append(dict(country_id=c,name=g[c]['LIVS_name'],government_seat_name=names[c][0],population_P0=q['migration_candidate_total'],urban_P0=q['migration_candidate_urban'],land_cells=len(ids),area_km2=round(len(ids)*K,2),screen6_cells=n6,coastal_cells=nc,low_coast_screen_cells=len(coastcells),min_height_m=int(dh.min()),median_height_m=med,max_height_m=int(dh.max()),basin_outlets=len(newid),outlets_to_sea=sum(1 for v in newid if v<=N),outlets_to_inland=sum(1 for v in newid if v>N),acc100_cells=na,capital_cell_candidate=central_i,water_market_cell_candidate=secondary if secondary>=0 else '',coastal_cell_candidate=port_i if port_i>=0 else '',previous_government_location_missing=True,prior_Hstrict_derived_counts_match=match,actual_supply=False))
save('country-terrain-177.tsv',country_rows);save('five-country-screens.tsv',specific);save('five-country-sites.tsv',sites)
# 17 previous civilization anchor sites exact crosswalk; changes to new outlet & height remain hypotheses.
cv=[]
for k,x in r.items():
 i=cell(float(x['coarse_point_lon']),float(x['coarse_point_lat']));assert land.ravel()[i]
 cv.append(dict(region_id=k,name=x['name'],anchor_cell=i,old_height_m=int(oldh.ravel()[i]),Hstrict_height_m=int(h.ravel()[i]),old_outlet=int(oldo.ravel()[i]),Hstrict_outlet=int(out.ravel()[i]),outlet_same=bool(oldo.ravel()[i]==out.ravel()[i]),old_accum=int(oldacc.ravel()[i]),Hstrict_accum=int(acc.ravel()[i]),political_ancestry=False))
save('civilization-modern-crosswalk.tsv',cv);cvpoint={x['region_id']:x['anchor_cell'] for x in cv}
# Candidate sea endpoints, independent of actual ports. Choose adjacent ocean cells on each coastal land candidate.
def waterpair(i,j):
 a1=np.array(ocean_neighbors(i),dtype=int);b1=np.array(ocean_neighbors(j),dtype=int);assert len(a1) and len(b1);return nearest(a1,b1)[:2]
# Island countries: each other physical component is evaluated vs largest physical component within that country.
# If a country has land cells but no selected coast on a component, cannot assert an ocean route.
island_pairs=[];sea_specs=[];land_routes=[]
for k,c in sorted(nidx.items()):
 ids=np.flatnonzero(a.ravel()==k);ct=C.Counter(labels.ravel()[ids].tolist())
 if len(ct)<=1:continue
 primary=ct.most_common(1)[0][0];pc=ids[(labels.ravel()[ids]==primary)&port.ravel()[ids]]
 for comp,n in sorted(ct.items()):
  if comp==primary:continue
  other=ids[(labels.ravel()[ids]==comp)&port.ravel()[ids]]
  row=dict(link_id=f'ISL-{c}-{comp}',country_id=c,primary_component=primary,other_component=comp,primary_own_cells=ct[primary],other_own_cells=n,coastal_candidates_primary=len(pc),coastal_candidates_other=len(other),land_a='',land_b='',water_a='',water_b='',coast_straight_km='',scope='candidate domestic island linkage',actual_port=False,actual_route=False)
  if len(pc) and len(other):
   x,y,ds=nearest(pc,other);wa,wb=waterpair(x,y);row.update(land_a=x,land_b=y,water_a=wa,water_b=wb,coast_straight_km=round(ds,3));sea_specs.append((row['link_id'],wa,wb))
  island_pairs.append(row)
save('island-links-93.tsv',island_pairs);assert len(island_pairs)==93
# Interregional: after W108 restoration, recompute class before routing; land first for any same physical component.
# For disconnected regions select nearest viable coastal interface on their physical component, not a political affiliation.
old_pairs=tab(old/'route-comparison.tsv');previous=[x for x in old_pairs if x['profile']=='land_only']
inter=[]
for x in previous:
 k=x['id'];c1=x['from'];c2=x['to'];i,j=cvpoint[c1],cvpoint[c2];connected=bool(labels.ravel()[i]==labels.ravel()[j])
 row=dict(id=k,region_a=c1,region_b=c2,old_common_land_connected=x['connected_common_land'],current_land_connected=connected,old_land_route_found=x['path_found'],candidate_interface_a='',candidate_interface_b='',entry_ocean_a='',entry_ocean_b='',land_feeder_a_km_straight='',land_feeder_b_km_straight='',actual_exchange_verified=False)
 land_routes.append((k,c1,c2,i,j,int(connected)))
 if not connected:
  ca=np.flatnonzero((port&(labels==labels.ravel()[i])).ravel());cb=np.flatnonzero((port&(labels==labels.ravel()[j])).ravel())
  if len(ca) and len(cb):
   pa=int(ca[np.argmin(dist(i,ca))]);pb=int(cb[np.argmin(dist(j,cb))]);wa,wb=waterpair(pa,pb)
   row.update(candidate_interface_a=pa,candidate_interface_b=pb,entry_ocean_a=wa,entry_ocean_b=wb,land_feeder_a_km_straight=round(float(dist(i,np.array([pa]))[0]),3),land_feeder_b_km_straight=round(float(dist(j,np.array([pb]))[0]),3))
   sea_specs.append((k,wa,wb));land_routes.extend([(k+'-FEEDA',c1,'shoreA',i,pa,1),(k+'-FEEDB',c2,'shoreB',j,pb,1)])
 inter.append(row)
save('exchange-16-current-topology.tsv',inter)
# Four coastal new-country interfaces: minimum geographic connector tree as a maritime alternative scenario.
# Landlocked P147 has no port endpoint and is not assigned one.
portpairs=[]
coast_sites={c:k for c,(i,j,k) in site_ids.items() if k>=0}
edges=[]
for c1,a1 in coast_sites.items():
 for c2,a2 in coast_sites.items():
  if c1<c2:edges.append((float(dist(a1,np.array([a2]))[0]),c1,c2))
parent={k:k for k in coast_sites}
def rootc(k):
 while parent[k]!=k:k=parent[k]
 return k
for ds,c1,c2 in sorted(edges):
 if rootc(c1)==rootc(c2):continue
 parent[rootc(c1)]=rootc(c2);a1,a2=coast_sites[c1],coast_sites[c2];wa,wb=waterpair(a1,a2);key='NEWSEA-'+c1+'-'+c2
 portpairs.append(dict(id=key,country_a=c1,country_b=c2,land_a=a1,land_b=a2,water_a=wa,water_b=wb,shore_straight_km=round(ds,3),scope='geographic minimum candidate connection tree, no treaty or operating port',actual=False))
 sea_specs.append((key,wa,wb))
save('five-country-coastal-network.tsv',portpairs);assert len(portpairs)==3
# five country capital proxy to own port if exists; for P147 landlocked, no sea route inferred. Land feeder candidates only.
for c,(i,j,k) in site_ids.items():
 if j>=0:land_routes.append((c+'-MARKET','seat','market',i,j,int(labels.ravel()[i]==labels.ravel()[j])))
 if k>=0:land_routes.append((c+'-COAST','seat','coast',i,k,int(labels.ravel()[i]==labels.ravel()[k])))
(p/'sea-pairs.txt').write_text(''.join(' '.join(map(str,x))+'\n' for x in sea_specs))
(p/'land-pairs.txt').write_text(''.join(' '.join(map(str,x))+'\n' for x in land_routes))
# topographical metrics and route arrays are independently reconstructed; derived design only.
summary={'W60_land_cells':int(oldland.sum()),'W108_Hstrict_land_cells':int(land.sum()),'common_cells':int(common.sum()),'new_land_with_Hstrict_height':int(newland.sum()),'old_lost_land':int(lost.sum()),'common_height_changed_cells':int(np.sum(common&(h!=oldh))),'common_outlet_changed_cells':int(np.sum(common&(out!=oldo))),'current_outlets':int(len(np.unique(out[land]))),'country_count':len(country_rows),'country_Hstrict_profile_matches':sum(x['prior_profile_counts_and_heights_match'] for x in country_rows),'five_country_cells':sum(x['land_cells'] for x in specific),'five_country_site_candidates':len(sites),'five_coast_candidate_count':sum(bool(x['coastal_cell_candidate']!='') for x in specific),'civilization_anchors':len(cv),'civilization_outlets_unchanged':sum(x['outlet_same'] for x in cv),'island_pairs':len(island_pairs),'island_pairs_with_screened_shore_both_ends':sum(x['water_a']!='' for x in island_pairs),'interregion_pairs':len(inter),'current_interregion_land_connected':sum(x['current_land_connected'] for x in inter),'old_interregion_land_connected':sum(x['old_common_land_connected']=='1' for x in inter),'new_country_sea_connector_proposals':len(portpairs),'sea_route_pairs':len(sea_specs),'land_route_pairs':len(land_routes),'actual_ports':0,'actual_capitals':0,'actual_historical_routes':0,'actual_water_supply':False,'production_authorization':False}
dump('audit.json',summary);print(json.dumps(summary,ensure_ascii=False,indent=2))
# hash only original/source dependencies, include pinned patches separately in archive.
dump('source-hashes.json',{str(f.relative_to(b)):{'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'bytes':f.stat().st_size} for f in sorted(used)})
