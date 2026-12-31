import numpy as np,csv,json,math,collections as C
from pathlib import Path
p=Path(__file__).resolve().parent;b=p.parent
def tab(f):return list(csv.DictReader(f.read_text(encoding='utf-8-sig').splitlines(),delimiter='\t'))
def save(f,rs):
 with (p/f).open('w',encoding='utf-8',newline='') as z:
  w=csv.DictWriter(z,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
base=p/'terrain-base';h=np.fromfile(base/'Hstrict-z.bin','<i2').reshape(1500,3000);L=np.fromfile(base/'D-land.bin','u1').reshape(1500,3000).astype(bool);S=np.fromfile(base/'D-sea.bin','u1').reshape(1500,3000).astype(bool);out=np.fromfile(base/'Hstrict-out.bin','<i4').reshape(1500,3000);acc=np.fromfile(base/'Hstrict-acc.bin','<i4').reshape(1500,3000)
H,W=L.shape;R=1250;lat=np.arcsin(1-2*(np.arange(H)+.5)/H);lon=(np.arange(W)+.5)*2*np.pi/W-np.pi;ew=2*R*np.arcsin(np.cos(lat)*math.sin(math.pi/W));ns=R*np.abs(np.diff(lat));N=H*W
def metric(u,v):
 y,x=divmod(u,W);yy,xx=divmod(v,W);dl=(lon[xx]-lon[x]);return 2*R*math.asin(math.sqrt(max(0,min(1,math.sin((lat[y]-lat[yy])/2)**2+math.cos(lat[y])*math.cos(lat[yy])*math.sin(dl/2)**2))))
def conn(u,v,diag=False):
 y,x=divmod(u,W);yy,xx=divmod(v,W);dx=min((xx-x)%W,(x-xx)%W);dy=abs(y-yy);return (dx+dy==1) or (diag and dx==dy==1)
def pathgroup(f):
 d=C.defaultdict(list)
 for a in tab(f):d[a['id'],a['profile']].append(int(a['cell_id']))
 return d
landp=pathgroup(p/'land-paths.tsv');seap=pathgroup(p/'sea-paths.tsv')
seaends={};landends={}
for line in (p/'sea-pairs.txt').read_text().splitlines():
 i,a,c=line.split();seaends[i]=(int(a),int(c))
for line in (p/'land-pairs.txt').read_text().splitlines():
 i,a,c,x,y,ok=line.split();landends[i]=(int(x),int(y),bool(int(ok)))
tests=[];seast=C.Counter();landst=C.Counter()
for q in tab(p/'sea-route-comparison.tsv'):
 id=q['id'];pr=q['profile'];st=q['status'];cap=int(q['minimum_depth_proxy_m']);i,j=seaends[id];path=seap[id,pr];valid=lambda u:S.ravel()[u] and -int(h.ravel()[u])>=cap
 assert S.ravel()[i] and S.ravel()[j]
 if st=='endpoint_depth_proxy_fail':ok=(not valid(i) or not valid(j)) and not path
 elif st=='same_water_cell_resolution_limit':ok=i==j and path==[i] and valid(i) and q['distance_km']==''
 elif st=='no_path_with_proxy':ok=not path # absence is solver output only; no independent global reach proof here
 else:
  assert len(path)==int(q['path_cells']) and path[0]==i and path[-1]==j
  d=0;dep=20000;ok=True
  for u in path:ok&=bool(valid(u));dep=min(dep,-int(h.ravel()[u]))
  for u,v in zip(path,path[1:]):
   ok&=conn(u,v,True);y,x=divmod(u,W);yy,xx=divmod(v,W)
   if y!=yy and x!=xx:ok&=bool(valid(y*W+xx) and valid(yy*W+x))
   d+=metric(u,v)
  ok&=abs(d-float(q['distance_km']))<0.00015 and dep==int(q['minimum_path_depth_m'])
 seast[pr,st]+=1
 tests.append(dict(mode='sea',id=id,profile=pr,status=st,matched=bool(ok),actual_transport=False))
for q in tab(p/'land-route-comparison.tsv'):
 id=q['id'];pr=q['profile'];i,j,connected=landends[id];path=landp[id,pr];found=int(q['path_found'])
 if not found:ok=not path
 else:
  assert len(path)==int(q['path_cells']) and path[0]==i and path[-1]==j
  d=cost=gmax=0.;ok=True
  for u,v in zip(path,path[1:]):
   ok&=bool(L.ravel()[u] and L.ravel()[v] and conn(u,v));ds=metric(u,v);g=abs(int(h.ravel()[u])-int(h.ravel()[v]))/(ds*1000);d+=ds;cost+=ds*(1 if pr=='land_only' else 1+3*g);gmax=max(gmax,g)
  ok&=abs(d-float(q['distance_km']))<.00015 and abs(cost-float(q['cost_km_proxy']))<.00015 and abs(gmax-float(q['max_coarse_grade']))<.00015 and (pr=='land_only' or gmax<=(.12 if pr=='grade12' else .06)+1e-8)
 landst[pr,'found' if found else 'not_found']+=1
 tests.append(dict(mode='land',id=id,profile=pr,status='found' if found else 'not_found',matched=bool(ok),actual_transport=False))
assert all(x['matched'] for x in tests);save('route-verification.tsv',tests)
summary={'compared_sea_routes':len(seaends),'compared_land_routes':len(landends),'route_case_checks':len(tests),'matched_checks':sum(x['matched'] for x in tests),'sea_status':{'|'.join(k):v for k,v in seast.items()},'land_status':{'|'.join(k):v for k,v in landst.items()},'no_path_independently_certified':False,'actual_navigation_verified':False}
(p/'route-audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False,indent=2))
# Rescreen previous sites against exact current Hstrict data; compare like-for-like T6 constraints, no new historical adoption.
old=b/'livs-ancient-regions-r01'
oldsites=[]
for x in tab(old/'old-life-site-candidates.tsv'):
 oldsites.append((x['site_id'],int(x['cell_id']),x['role'],int(x['same_basin'])))
for x in tab(old/'large-catchment-candidates.tsv'):
 if not x['existing_region'] and x['proposed_site_cell']:oldsites.append(('BASIN-'+x['basin_id'],int(x['proposed_site_cell']),'large_extra',int(x['basin_id'])))
alt=tab(old/'CV17-alternative-catchment.tsv')[0]
if alt['site_cell_id']:oldsites.append(('CV17-ALT',int(alt['site_cell_id']),'alternate',int(alt['alternative_basin'])))
oldz=np.load(old/'geo-source/elevation-candidate.npz');ro=np.load(old/'routed/watershed-candidate.npz'); old_height=oldz['height_m'].ravel(); old_acc=ro['accum_cells'].ravel()
def geom(i):
 y,x=divmod(i,W);nb=[y*W+(x+1)%W,y*W+(x-1)%W]+([i-W] if y else [])+([i+W] if y<H-1 else [])
 nb=[j for j in nb if L.ravel()[j]]
 grade=max((abs(int(h.ravel()[i])-int(h.ravel()[j]))/(metric(i,j)*1000) for j in nb),default=0)
 ad=max([int(acc.ravel()[j]) for j in nb if out.ravel()[j]==out.ravel()[i]],default=0)
 return len(nb),grade,ad
site=[]
for id,i,role,k in oldsites:
 n,gd,ad=geom(i);ok=bool(L.ravel()[i] and 0<h.ravel()[i]<=1500 and n>=2 and gd<=.06 and ad>=20 and acc.ravel()[i]<1000)
 site.append(dict(site_id=id,role=role,cell_id=i,old_height_m=int(old_height[i]),current_height_m=int(h.ravel()[i]),old_outlet=k,current_outlet=int(out.ravel()[i]),old_accum=int(old_acc[i]),current_accum=int(acc.ravel()[i]),current_adjacent_accum_proxy=ad,current_max_grade=round(gd,7),current_like_for_like_T6=ok if role!='coastal_interface_candidate' else '',continuity_of_settlement=False))
save('previous-life-site-rescreen.tsv',site)
s0=[x for x in site if x['role']!='coastal_interface_candidate']
summary2={'previous_site_records':len(site),'same_outlet_records':sum(x['old_outlet']==x['current_outlet'] for x in site),'T6_comparable_records':len(s0),'T6_still_pass':sum(x['current_like_for_like_T6'] for x in s0),'T6_revisit':sum(not x['current_like_for_like_T6'] for x in s0),'historical_settlement_proven':0}
(p/'life-site-rescreen-audit.json').write_text(json.dumps(summary2,ensure_ascii=False,indent=2)+'\n');print(summary2)
