from pathlib import Path
import csv,json,math,collections as C,hashlib,heapq,sys
import numpy as np
from scipy.ndimage import label
from scipy.spatial import cKDTree
P=Path(__file__).resolve().parent; B=P.parent
def read(p):return list(csv.DictReader((B/p).read_text(encoding='utf-8-sig').splitlines(),delimiter='\t'))
def write(name,rows):
 with (P/name).open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
m='livs-modern-geography-r01/';g='livs-history-society-r05/';h='livs-founding-history-r02/';l='livs-life-history-integration-r01/'
geo=read(g+'geo-177-crosswalk.tsv'); by={r['country_id']:r for r in geo}; grid={int(r['stable_grid_index']):r for r in geo}; base=read(g+'all-177-index.tsv');baseby={r['country_id']:r for r in base}
line={r['country_id']:r for r in read(h+'countries-177-lineage.tsv')};prev=read(l+'133-local-site-candidates.tsv')
source=json.loads((B/l/'source-hashes.json').read_text());assert all(hashlib.sha256((B/k).read_bytes()).hexdigest()==v for k,v in source.items())
db=np.load(B/m/'Hstrict-exact-geography.npz'); z,land,sea,out,acc=[db[k].ravel() for k in ['z','land','sea','out','acc']];H,W=db['land'].shape;N=H*W
terr=np.load(B/g/'geo-source/territory.npz')['territorial_index_candidate'].ravel()
assert np.array_equal(land.astype(bool),np.load(B/g/'geo-source/territory.npz')['physical_land_candidate'].ravel())
L=land.reshape(H,W).astype(bool);Z=z.reshape(H,W);O=out.reshape(H,W);A=acc.reshape(H,W);S=sea.reshape(H,W).astype(bool)
lat=np.arcsin(1-2*(np.arange(H)+.5)/H);lon=(np.arange(W)+.5)*2*np.pi/W-np.pi;ew=2*1250*np.arcsin(np.cos(lat)*math.sin(math.pi/W));ns=1250*np.abs(np.diff(lat))
def ve(i):
 i=np.asarray(i,dtype=int);y,x=np.divmod(i,W);return np.stack([np.cos(lat[y])*np.cos(lon[x]),np.cos(lat[y])*np.sin(lon[x]),np.sin(lat[y])],axis=-1)
def dkm(i,j):
 v=np.linalg.norm(ve(i)-ve(j),axis=-1);return 2500*np.arcsin(np.minimum(1,v/2))
def loc(i):y,x=divmod(i,W);return round(math.degrees(lat[y]),5),round(math.degrees(lon[x]),5)
grade=np.zeros((H,W),np.float32);nb=np.zeros((H,W),np.uint8);adj=np.zeros((H,W),np.int32);coast=np.zeros((H,W),bool)
for shift,axis,metric in [(1,1,ew[:,None]),(-1,1,ew[:,None]),(1,0,np.r_[1,ns][:,None]),(-1,0,np.r_[ns,1][:,None])]:
 valid=L&np.roll(L,shift,axis);seaward=L&np.roll(S,shift,axis)
 if axis==0:
  if shift==1:valid[0]=False;seaward[0]=False
  else:valid[-1]=False;seaward[-1]=False
 slope=np.abs(Z.astype(np.float32)-np.roll(Z,shift,axis).astype(np.float32))/(metric*1000);grade[valid]=np.maximum(grade[valid],slope[valid]);nb[valid]+=1;coast|=seaward
 same=valid&(O==np.roll(O,shift,axis));adj[same]=np.maximum(adj[same],np.roll(A,shift,axis)[same])
gf=grade.ravel();nf=nb.ravel();af=adj.ravel();cf=coast.ravel()
def screen(grade_limit=.06,height=1500,flow=20,width=1000):
 return (land>0)&(nf>=2)&(z>0)&(z<=height)&(gf<=grade_limit)&(af>=flow)&(acc<width)
t6=screen();lowcoast=(land>0)&cf&(nf>=2)&(z>0)&(z<=150)&(gf<=.06)
# 4-neighbour land components with periodic longitude, same topology as prior records.
cc,n=label(L);parent=np.arange(n+1)
def root(k):
 while parent[k]!=k:parent[k]=parent[parent[k]];k=parent[k]
 return k
for a,b in zip(cc[:,0],cc[:,-1]):
 if a and b:parent[root(a)]=root(b)
cc=np.array([root(i) for i in range(n+1)])[cc].ravel()
countries={r['country_id']:np.flatnonzero((terr==i)&(land>0)) for i,r in grid.items()}
for co,ids in countries.items():assert len(ids)==int(by[co]['country_cells'])
# geographic regional nearest known C1/C2 cells, mainland only (shared physical land component).
mainidx=cc[countries['N01'][0]] # not assume first cell mainland! use largest component
mainidx=C.Counter(cc[countries['N01']]).most_common(1)[0][0]
trees={}
for k in ['C1','C2']:
 ci=np.concatenate([countries[r['country_id']] for r in geo if r['original_continent_label']==k]);ci=ci[cc[ci]==mainidx];trees[k]=(cKDTree(ve(ci)),ci)
unresolved=[r for r in geo if r['original_continent_label']=='未確定'];assert len(unresolved)==32
def nearest(ids,tree,ci):
 di,ix=tree.query(ve(ids));i=int(np.argmin(di));return float(2500*np.arcsin(min(1,di[i]/2))),int(ci[ix[i]])
def neighbor4(i):
 y,x=divmod(i,W)
 return [y*W+(x-1)%W,y*W+(x+1)%W]+([i-W] if y else [])+([i+W] if y+1<H else [])
def contacts(ids,code):
 outc=C.Counter()
 for i in ids:
  for j in neighbor4(int(i)):
   if land[j] and int(terr[j])!=code and int(terr[j]) in grid:outc[grid[int(terr[j])]['country_id']]+=1
 return outc
if '--reuse-geo' in sys.argv:
 regrows=read('livs-region-seat-site-r01/32-geography-evidence.tsv')
else:
 regrows=[]
 for r in unresolved:
  co=r['country_id'];ids=countries[co]; l1,k1=nearest(ids,*trees['C1']);l2,k2=nearest(ids,*trees['C2']);ct=contacts(ids,int(r['stable_grid_index']))
  regrows.append(dict(country_id=co,name=r['LIVS_name'],source_motif=r['real_geography_reference'],old_region=r['original_continent_label'],physical_class=r['physical_class'],nearest_physical_mainland=r['nearest_mainland_candidate'],nearest_physical_mainland_km=r['nearest_mainland_km'],C1_mainland_known_km=round(l1,3),C1_closest_country=grid[int(terr[k1])]['country_id'],C2_mainland_known_km=round(l2,3),C2_closest_country=grid[int(terr[k2])]['country_id'],direct_contacts=';'.join(k+':'+str(v) for k,v in ct.most_common()),forum_old=r['forum_candidate'],lat=r['centroid_lat_deg'],lon=r['centroid_lon_deg'],nearest_mainlands=r['nearest_all_mainlands_km']))
 write('32-geography-evidence.tsv',regrows)
 for r in regrows: print(r['country_id'],r['name'],'C1',r['C1_mainland_known_km'],r['C1_closest_country'],'C2',r['C2_mainland_known_km'],r['C2_closest_country'],r['direct_contacts'])
# Preserve original labels; add a separate proposed geography/cultural sea-region dimension.
auth={v[0]:v[1:] for v in [s.split('|') for s in (P/'region-authored.txt').read_text().splitlines() if s]}
assert len(auth)==32 and set(auth)=={x['country_id'] for x in regrows}
reg=[]
for x in regrows:
 c,zone,why=auth[x['country_id']]
 reg.append(dict(**x,proposed_region_base=c,proposed_geographic_label=c+('島嶼' if x['physical_class']=='島嶼のみ' else ''),subregion_candidate=zone,individual_reason=why,forum_new=x['forum_old'],forum_changed=False,actual_sovereignty_changed=False,adopted=False))
write('32-region-proposals.tsv',reg)
proposal={x['country_id']:x for x in reg}
write('177-region-ledger.tsv',[dict(country_id=x['country_id'],name=x['LIVS_name'],old_label=x['original_continent_label'],proposed_label=proposal[x['country_id']]['proposed_geographic_label'] if x['country_id'] in proposal else x['original_continent_label'],subregion_candidate=proposal[x['country_id']]['subregion_candidate'] if x['country_id'] in proposal else '',physical_class=x['physical_class'],forum_preserved=x['forum_candidate'],changed=x['country_id'] in proposal,formal=False) for x in geo])
# Geographic route under conservative within-country four-neighbour grade constraint.
def route(s,t,code,limit=.06):
 if s==t:return [s],0.,0.
 dist={s:0.}; parent={};q=[(0.,s)]
 while q:
  dd,i=heapq.heappop(q)
  if dd!=dist[i]:continue
  if i==t:
   path=[i]
   while path[-1]!=s:path.append(parent[path[-1]])
   path=path[::-1]
   grades=[abs(int(z[a])-int(z[b]))/(1000*step(a,b)) for a,b in zip(path,path[1:])]
   return path,dd,max(grades,default=0.)
  for j in neighbor4(i):
   if not land[j] or int(terr[j])!=code:continue
   ds=step(i,j)
   if abs(int(z[i])-int(z[j]))/(1000*ds)>limit:continue
   nd=dd+ds
   if nd<dist.get(j,float('inf')):dist[j]=nd;parent[j]=i;heapq.heappush(q,(nd,j))
 return [],None,None
def step(i,j):
 yi,xi=divmod(i,W);yj,xj=divmod(j,W)
 return float(ew[yi] if yi==yj else ns[min(yi,yj)])
# Existing government seat vs nearby T6. Keep if T6, otherwise earliest nearest viable candidate
# in same land component, distinct from market, coast. Maintain historical old coordinate as proposal.
fives=read(m+'five-country-sites.tsv');byfive=C.defaultdict(dict)
for x in fives:byfive[x['country_id']][x['role']]=x
seats=[];seatpaths=[];seatroutes=[];siteprofiles=[]
for co,fs in byfive.items():
 a0=fs['government_seat_candidate'];old=int(a0['cell_id']); market=int(fs['regional_water_market_candidate']['cell_id']); coast0=fs.get('coast_interface_candidate'); shore=int(coast0['cell_id']) if coast0 else None; code=int(by[co]['stable_grid_index']);ids=countries[co]
 assert int(terr[old])==int(terr[market])==code
 def record(label,i):
  la,lo=loc(i)
  siteprofiles.append(dict(country_id=co,role=label,cell_id=i,lat=la,lon=lo,height_m=int(z[i]),max_grade=round(float(gf[i]),7),adjacent_acc=int(af[i]),T6=bool(t6[i]),site_acc=int(acc[i]),outlet=int(out[i]),coast=bool(cf[i])))
 record('old_government_location',old)
 # when original fails strict screen, search within 25km, same island, distinct functions
 candidates=ids[t6[ids]&(cc[ids]==cc[old])&(ids!=market)&(ids!=(shore if shore is not None else -1))]
 dd=dkm(candidates,old) if len(candidates) else []
 if len(candidates):near=candidates[np.argsort(dd,kind='stable')]
 else:near=[]
 selected=None;tested=0
 options=[old] if t6[old] else []
 options+=list(int(j) for j in near if float(dkm(j,old))<=25 and j!=old)
 for j in options:
  tested+=1
  if not route(j,market,code)[0]:continue
  if shore is not None and not route(j,shore,code)[0]:continue
  selected=j;break
 if selected is None:selected=old;status='no_T6_route_supported_alternative_within25km'
 else:status='retain_old_T6' if selected==old else 'nearest_T6_connected_within25km'
 la,lo=loc(selected);record('recommended_government_location',selected);record('prior_market',market)
 if shore is not None:record('prior_coast_interface',shore)
 seats.append(dict(country_id=co,name=by[co]['LIVS_name'],government_seat_name=a0['name'],old_cell=old,recommended_cell=selected,lat=la,lon=lo,shift_km=round(float(dkm(selected,old)),5),height_m=int(z[selected]),max_grade=round(float(gf[selected]),7),adjacent_acc=int(af[selected]),T6=bool(t6[selected]),old_T6=bool(t6[old]),market_cell=market,coast_cell=shore if shore is not None else '',T6_options_in_25km=sum(float(dkm(int(k),old))<=25 for k in near),tested_candidates=tested,proposal_status=status,actual_government_seat=False,actual_water=False))
 for label,src in [('old',old),('recommended',selected)]:
  for kind,dest in [('market',market),('coast',shore)]:
   if dest is None:continue
   path,km,gr=route(src,dest,code)
   seatroutes.append(dict(country_id=co,site_version=label,target=kind,source_cell=src,target_cell=dest,grade_limit=.06,path_found=bool(path),route_km=round(km,5) if path else '',max_segment_grade=round(gr,7) if path else '',route_cells=len(path),actual_road=False))
   for n,i in enumerate(path):seatpaths.append(dict(country_id=co,site_version=label,target=kind,sequence=n,cell_id=i))
write('5-government-seat-proposals.tsv',seats);write('5-government-route-comparison.tsv',seatroutes);write('5-government-route-paths.tsv',seatpaths);write('5-government-site-profiles.tsv',siteprofiles)
print('seat results')
for x in seats:print(x)
# 14 previous failed T6: original site must remain, potentially inland paired candidate.
# Strict site on same land component connected by 4-neighbor own-land slope <=6%. If absent, 
# preserve an alternate T6 only on separate component without implying a route between.
screen10=screen(flow=10);screen12=screen(grade_limit=.12);screen3000=screen(height=3000);screen4500=screen(height=4500)
life=[];lifepaths=[];sensitivity=[]
for x in prev:
 if x['T6']=='True':continue
 co=x['country_id'];i=int(x['site_cell']);code=int(by[co]['stable_grid_index']);ids=countries[co]
 assert bool(t6[i])==False and int(t6[ids].sum())==int(x['country_T6_count'])
 strictids=ids[t6[ids]];same=strictids[cc[strictids]==cc[i]]
 if len(same):same=same[np.argsort(dkm(same,i),kind='stable')]
 if len(strictids):strictids=strictids[np.argsort(dkm(strictids,i),kind='stable')]
 chosen=None;path=[];km=None;gr=None
 for j in same:
  j=int(j)
  if float(dkm(j,i))>25:break
  pp,dist0,gg=route(i,j,code)
  if pp:chosen=j;path=pp;km=dist0;gr=gg;break
 if chosen is not None:status='paired_T6_same_component_route'; alt=chosen
 elif len(strictids):alt=int(strictids[0]);status='T6_other_or_unconnected_component_or_over25km'
 else:alt=None;status='no_T6_countrywide'
 if alt is not None:
  la,lo=loc(alt);alt_h=int(z[alt]);alt_adj=int(af[alt]);alt_grade=round(float(gf[alt]),7)
 else:la=lo=alt_h=alt_adj=alt_grade=''
 # sensitivity an actual set, different from established requirement; no relaxed acceptance.
 for lab,screen0 in [('T6',t6),('T6_adj10',screen10),('grade12_adj20',screen12),('height3000',screen3000),('height4500',screen4500)]:
  q=ids[screen0[ids]];sensitivity.append(dict(country_id=co,profile=lab,count=len(q),example_cell=int(q[np.argmin(dkm(q,i))]) if len(q) else '',formal_settlement=False))
 life.append(dict(country_id=co,name=x['name'],original_site=i,original_role=x['rule'],original_height=int(z[i]),original_adjacent_acc=int(af[i]),original_grade=round(float(gf[i]),7),country_T6_count=len(strictids),same_component_T6_count=len(same),alternative_T6_cell=alt if alt is not None else '',alternative_lat=la,alternative_lon=lo,alternative_height=alt_h,alternative_grade=alt_grade,alternative_adjacent_acc=alt_adj,alternative_distance_km=round(float(dkm(alt,i)),5) if alt is not None else '',path_found=bool(path),path_km=round(km,5) if path else '',route_max_grade=round(gr,7) if path else '',condition=status,has_actual_water=False,actual_settlement=False))
 for nn,k in enumerate(path):lifepaths.append(dict(country_id=co,sequence=nn,cell_id=k))
write('14-life-site-resolution.tsv',life);write('14-life-site-paths.tsv',lifepaths);write('14-life-site-sensitivity.tsv',sensitivity)
print('life results')
for x in life:print(x)
print('summary',C.Counter(x['condition'] for x in life))
# Extended 100km case: exact same component, still domestic route. Distinguish
# long-distance paired living/service site from near-site alternative and do not rewrite history.
extended=[]; extendedpaths=[]
for x in life:
 if x['condition']!='T6_other_or_unconnected_component_or_over25km':continue
 co=x['country_id'];i=x['original_site'];code=int(by[co]['stable_grid_index']);ids=countries[co]
 cand=ids[t6[ids]&(cc[ids]==cc[i])]
 cand=cand[np.argsort(dkm(cand,i),kind='stable')]
 for j in cand:
  j=int(j);d=float(dkm(i,j))
  if d>100:break
  path,km,gr=route(i,j,code)
  if not path:continue
  extended.append(dict(country_id=co,old_site=i,alternative_cell=j,distance_km=round(d,5),route_km=round(km,5),max_grade=round(gr,7),status='separate_regional_T6_candidate_25_to100km_connected',actual_road=False,actual_history=False))
  for k,v in enumerate(path):extendedpaths.append(dict(country_id=co,sequence=k,cell_id=v))
  break
 else:extended.append(dict(country_id=co,old_site=i,alternative_cell='',distance_km='',route_km='',max_grade='',status='no_connected_alternative_within100km',actual_road=False,actual_history=False))
if extended:write('14-extended-check.tsv',extended)
if extendedpaths:write('14-extended-paths.tsv',extendedpaths)
# Independent sensitivity for government seat: precompute route distances (4-neighbour strict).
def distance_map(s,code,limit=.06):
 ds={s:0.};q=[(0.,s)]
 while q:
  dd,i=heapq.heappop(q)
  if dd!=ds[i]:continue
  for j in neighbor4(i):
   if not land[j] or int(terr[j])!=code:continue
   d=step(i,j)
   if abs(int(z[i])-int(z[j]))/(1000*d)>limit:continue
   nd=dd+d
   if nd<ds.get(j,float('inf')):ds[j]=nd;heapq.heappush(q,(nd,j))
 return ds
seat_sens=[]
for x in seats:
 co=x['country_id'];code=int(by[co]['stable_grid_index']);old=x['old_cell'];sel=x['recommended_cell'];ma=x['market_cell'];sh=x['coast_cell'];ids=countries[co]
 q=ids[t6[ids]&(cc[ids]==cc[old])&(ids!=ma)&(ids!=(sh if sh!='' else -1))]
 dm=distance_map(ma,code); dc=distance_map(sh,code) if sh!='' else None
 q=[int(k) for k in q if dkm(int(k),old)<=25 and int(k) in dm and (dc is None or int(k) in dc)]
 assert sel in q
 options={'preserve_nearest_T6':sel,'least_total_market_coast_route':min(q,key=lambda i:(dm[i]+(dc[i] if dc is not None else 0),dkm(i,old),i)),'lowest_local_max_grade':min(q,key=lambda i:(gf[i],dkm(i,old),i)),'highest_adjacent_acc_proxy':min(q,key=lambda i:(-af[i],dkm(i,old),i))}
 for k,i in options.items():
  seat_sens.append(dict(country_id=co,criterion=k,site_cell=i,shift_km=round(float(dkm(i,old)),5),adjacent_acc=int(af[i]),height_m=int(z[i]),max_grade=round(float(gf[i]),7),to_market_km=round(dm[i],5),to_coast_km=round(dc[i],5) if dc is not None else '',route_sum_km=round(dm[i]+(dc[i] if dc is not None else 0),5),valid_options=len(q),selected=i==sel,actual_supply=False))
write('5-government-alternative-comparison.tsv',seat_sens)
# 8 unresolved cases: retain original plus graded diagnostic, not promotion to T6.
cond=[]
for x in life:
 if x['condition']!='no_T6_countrywide':continue
 co=x['country_id'];i=x['original_site'];ids=countries[co]
 lab='grade12_adj20' if co=='P076' else ('height3000' if co=='P080' else 'T6_adj10')
 scr={'grade12_adj20':screen12,'height3000':screen3000,'T6_adj10':screen10}[lab];q=ids[scr[ids]];j=int(q[np.argmin(dkm(q,i))]) if len(q) else None
 cond.append(dict(country_id=co,name=x['name'],original_point=i,country_min_height=int(z[ids].min()),country_median_height=float(np.median(z[ids])),country_max_height=int(z[ids].max()),country_max_adjacent_flow=int(af[ids].max()),diagnostic_profile=lab,diagnostic_count=len(q),diagnostic_cell=j if j is not None else '',diagnostic_height=int(z[j]) if j is not None else '',diagnostic_grade=round(float(gf[j]),7) if j is not None else '',diagnostic_adjacent_acc=int(af[j]) if j is not None else '',diagnostic_distance_km=round(float(dkm(i,j)),5) if j is not None else '',T6=False,actual_water=False,actual_settlement=False))
write('8-unresolved-conditions.tsv',cond)
# verify each path, stable site references, region mapping and thresholds independently
def audit_path(ps,co,expected_start,expected_end):
 code=int(by[co]['stable_grid_index'])
 assert ps[0]==expected_start and ps[-1]==expected_end and all(land[i] and int(terr[i])==code for i in ps)
 for i,j in zip(ps,ps[1:]):assert j in neighbor4(i) and abs(int(z[i])-int(z[j]))/(1000*step(i,j))<=.06+1e-10
route_checks=0
for row in seatroutes:
 assert row['path_found'];ps=[x['cell_id'] for x in seatpaths if x['country_id']==row['country_id'] and x['site_version']==row['site_version'] and x['target']==row['target']]
 audit_path(ps,row['country_id'],row['source_cell'],row['target_cell']);route_checks+=1
for row in life:
 if row['path_found']:
  ps=[x['cell_id'] for x in lifepaths if x['country_id']==row['country_id']]
  audit_path(ps,row['country_id'],row['original_site'],row['alternative_T6_cell']);route_checks+=1
for row in extended:
 if row['alternative_cell']!='':
  ps=[x['cell_id'] for x in extendedpaths if x['country_id']==row['country_id']]
  audit_path(ps,row['country_id'],row['old_site'],row['alternative_cell']);route_checks+=1
assert len(reg)==32 and len(seats)==5 and len(life)==14 and len(cond)==8
assert all(x['T6'] for x in seats)
newlife=sum(x['path_found'] for x in life)+sum(x['alternative_cell']!='' for x in extended)
audit=dict(region_proposals=32,unchanged_region_labels=145,geographic_region_candidate_total=177,region_proposed_base_counts=dict(C.Counter(x['proposed_region_base'] for x in reg)),political_forum_changes=0,government_seat_names_preserved=5,government_T6_candidates=sum(x['T6'] for x in seats),government_retained=sum(x['old_cell']==x['recommended_cell'] for x in seats),government_moved=sum(x['old_cell']!=x['recommended_cell'] for x in seats),government_route_comparisons=len(seatroutes),government_alternative_cases=len(seat_sens),life_sites_14=len(life),local_T6_pairs=sum(x['path_found'] for x in life),extended_T6_pairs=sum(x['alternative_cell']!='' for x in extended),life_sites_unresolved=len(life)-newlife,life_unresolved_strict_countrywide=len(cond),prior_163_with_T6=163,now_with_T6_candidates=163+newlife,all_route_path_checks=route_checks,actual_roads=0,actual_historical_settlements=0,actual_government_seats=0,actual_water=False,actual_ports=0,production_authorization=False)
(P/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
inputs=[g+'geo-177-crosswalk.tsv',g+'all-177-index.tsv',g+'geo-source/territory.npz',m+'Hstrict-exact-geography.npz',m+'five-country-sites.tsv',l+'133-local-site-candidates.tsv',h+'countries-177-lineage.tsv',l+'source-hashes.json',*source.keys()]
(P/'source-hashes.json').write_text(json.dumps({k:hashlib.sha256((B/k).read_bytes()).hexdigest() for k in inputs},indent=2)+'\n')
print(json.dumps(audit,ensure_ascii=False,indent=2))
# Final design recommendation based on multi-criteria comparisons, not blindly minimal displacement.
# All previous coordinates are retained as references and nothing is actually adopted.
decision={
 'P143':('least_total_market_coast_route','旧位置は未採用の代表座標。市場・沿岸の合計候補経路を92.89→59.83kmへ短縮し、T6を維持。給水は別拠点と検証'),
 'P144':('preserve_nearest_T6','旧地点の隣接集水代理1870を維持。距離優先候補は代理52で、水源確認前に置換する根拠が不足'),
 'P145':('least_total_market_coast_route','約2.30kmの近接移動で市場・海岸候補双方への経路を短縮し、傾斜・集水代理も改善'),
 'P146':('least_total_market_coast_route','市場側の内陸水系を共有する候補。沿岸への距離増加と水供給の課題は残る'),
 'P147':('least_total_market_coast_route','低標高・低傾斜・市場への接続を優先。内陸小国のため海港を付加しない')}
final_seats=[]; final_paths=[]; final_routes=[]
for x in seats:
 co=x['country_id'];crit,why=decision[co];q=next(y for y in seat_sens if y['country_id']==co and y['criterion']==crit);j=q['site_cell'];code=int(by[co]['stable_grid_index']);la,lo=loc(j)
 final_seats.append(dict(country_id=co,name=x['name'],government_seat_name=x['government_seat_name'],old_cell=x['old_cell'],nearest_T6_cell=x['recommended_cell'],proposed_cell=j,lat=la,lon=lo,shift_km=q['shift_km'],height_m=q['height_m'],max_grade=q['max_grade'],adjacent_acc=q['adjacent_acc'],T6=bool(t6[j]),market_cell=x['market_cell'],coast_cell=x['coast_cell'],decision_criterion=crit,reason=why,to_market_km=q['to_market_km'],to_coast_km=q['to_coast_km'],actual_seat=False,actual_capacity=False,formal=False))
 for kind,dest in [('market',x['market_cell']),('coast',x['coast_cell'])]:
  if dest=='':continue
  path,km,gr=route(j,dest,code);assert path;audit_path(path,co,j,dest)
  final_routes.append(dict(country_id=co,target=kind,source_cell=j,target_cell=dest,distance_km=round(km,5),max_grade=round(gr,7),route_cells=len(path),actual_road=False))
  final_paths.extend(dict(country_id=co,target=kind,sequence=n,cell_id=i) for n,i in enumerate(path))
write('5-government-final-design-candidates.tsv',final_seats);write('5-government-final-paths.tsv',final_paths);write('5-government-final-routes.tsv',final_routes)
audit['government_initial_nearest_T6_retained']=audit.pop('government_retained');audit['government_initial_nearest_T6_moved']=audit.pop('government_moved')
audit['government_final_retained']=sum(x['old_cell']==x['proposed_cell'] for x in final_seats);audit['government_final_moved']=sum(x['old_cell']!=x['proposed_cell'] for x in final_seats)
audit['government_final_route_checks']=len(final_routes);audit['all_route_path_checks']+=len(final_routes)
(P/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
print('final government',[(x['country_id'],x['proposed_cell'],x['shift_km'],x['height_m'],x['adjacent_acc']) for x in final_seats])
