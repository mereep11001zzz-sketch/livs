#!/usr/bin/env python3
"""W117 independent terrain and fixed geography. No climate read, no terrain edit."""
import argparse,pathlib,json,csv,hashlib
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import maximum_filter
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=Path(__file__).parent);p.add_argument('--F-height',type=Path);p.add_argument('--F-patch',type=Path);p.add_argument('--K-height',type=Path);p.add_argument('--K-patch',type=Path);a=p.parse_args();o=a.out
s=Path('/tmp/livs-w110-shared');w=Path('/tmp/livs-w114-root/expanded-model-reference.json');w115=Path('/tmp/livs-w115-terrain/terrain-review.json')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def arrsha(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
t=np.load(s/'combined-land-topology.npz');l=t['landmask'];oc=t['largest_ocean_4near'];owner=np.load(s/'territorial-allocation-W108.npz')['territorial_index_candidate']
D=np.fromfile('/tmp/livs-w111-terrain-work/D-height_m.bin',dtype='<i2').reshape(1500,3000);E=np.fromfile('/tmp/livs-w115-terrain-work/E-height_m.bin',dtype='<i2').reshape(1500,3000)
j=json.load(open(w115));assert arrsha(D)==j['D_native_sha256'] and arrsha(E)==j['E_native_sha256']
assert arrsha(l)==j['land_sha256'] and arrsha(oc)==j['ocean_sha256'] and arrsha(owner)==j['territory_sha256']
hubs_path=Path('/tmp/livs-w111-terrain-work/hubs.json');hubs=json.load(open(hubs_path));hids=np.array([q['cell_id'] for q in hubs]);assert len(hids)==len(set(hids))==397
pd=Path('/tmp/livs-w111-terrain/D-from-L-height-patch.npz');pl=s/'L-from-C-height-patch.npz';dids=np.load(pd)['cell_id'];lids=np.load(pl)['cell_id'];assert len(dids)==706 and len(lids)==936
def xyz_ids(ids):
 r,c=np.divmod(ids,3000);lo=(c+.5)*2*np.pi/3000-np.pi;la=np.arcsin(1-2*(r+.5)/1500);return np.stack([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)],axis=-1)
def arc(d):return 2500*np.arcsin(np.clip(d/2,0,1))
def chord(d):return 2*np.sin(d/2500)
def llxyz(lo,la):
 lo,la=np.radians([lo,la]);return np.array([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)])
sites=[q for q in json.load(open(w))['sites'] if q['source_set']=='expanded'];assert len(sites)==36
src={q['id']:q for q in j['sites']};assert set(src)=={q['id'] for q in sites}
lid=np.flatnonzero(l);landtree=cKDTree(xyz_ids(lid))
edge=oc&maximum_filter(l,size=3,mode=('nearest','wrap'));sea_tree=cKDTree(xyz_ids(np.flatnonzero(edge)))
rg={}
for q in sites:
 pt=llxyz(*q['livs_lon_lat']);rg[q['id']]={}
 for r in [5,15,30]:
  ids=lid[np.asarray(landtree.query_ball_point(pt,chord(r)),dtype=int)];co=arc(sea_tree.query(xyz_ids(ids))[0]) if len(ids) else np.array([])
  rg[q['id']][r]=(ids,co)
Z={'D':D,'E':E}
if a.F_height:
 F=np.fromfile(a.F_height,dtype='<i2').reshape(1500,3000);Z['F']=F
 if a.F_patch:
  v=np.load(a.F_patch);f=D.copy();ids=v['cell_id'];f.ravel()[ids]=v['height_m'];assert np.array_equal(f,F)
if a.K_height:
 K=np.fromfile(a.K_height,dtype='<i2').reshape(1500,3000);Z['K']=K
 if a.K_patch:
  k=np.load(a.K_patch);r=F.copy();r.ravel()[k['cell_id']]=k['height_m'];assert np.array_equal(r,K)
res={'input_hashes':{str(p):sha(p) for p in [w,w115,pd,pl,hubs_path,s/'combined-land-topology.npz',s/'territorial-allocation-W108.npz']},'role_thresholds_from_W115':{'coastal_km_max':20,'coastal_elev_m_max':300,'highland_minus_coast_min_m':150,'ridge_minus_third_min_m':100,'inland_coast_distance_difference_min_km':10},'fixed_radius_world_km':[5,15,30],'terrains':{},'edge_comparisons':{}}
table=[];rows=[]
for name,h in Z.items():
 assert np.array_equal(h[~l],D[~l]) and np.all(h[l]>0)
 checks={'water_heights_identical_D':True,'all_397_hub_heights_identical_D':bool(np.array_equal(h.ravel()[hids],D.ravel()[hids])),'all_D_correction_heights_identical_D':bool(np.array_equal(h.ravel()[dids],D.ravel()[dids])),'all_L_correction_heights_identical_D':bool(np.array_equal(h.ravel()[lids],D.ravel()[lids]))}
 hc=np.where(l,h,0).reshape(300,5,600,5).mean((1,3))/np.maximum(l.reshape(300,5,600,5).mean((1,3)),1e-12)
 points=[]
 for q in sites:
  i,j=divmod(q['native_cell_id'],3000);r,c=divmod(q['coarse_cell_id'],600);assert (i//5,j//5)==(r,c) and bool(l[i,j])==q['D_native_land'] and int(owner[i,j])==q['territorial_index']
  m=src[q['id']];z=int(h[i,j]) if l[i,j] else None
  v={**{k:q[k] for k in ['id','group','role','native_cell_id','coarse_cell_id','livs_lon_lat','earth_lon_lat','territorial_index','coarse_land_fraction','D_coastline_distance_km','monthly_series_signature','point_usable','Earth_MERRA2_grid_elevation_m']},'native_land':bool(l[i,j]),'native_height_m':z,'coarse_mean_land_height_m':float(hc[r,c]) if q['coarse_land_fraction']>0 else None,'Earth_GMT_6min_height_m':m['Earth_GMT_relief_m'],'Earth_GMT_warped_native_center_m':m['warped_native_center_relief_m'],'native_minus_Earth_GMT_warp_m':float(z-m['warped_native_center_relief_m']) if z is not None else None,'neighborhood':{}}
  for r0,(ids,co) in rg[q['id']].items():
   vals=h.ravel()[ids];n=int(len(ids));data={'land_n':n,'land_cell_area_km2':n*4*np.pi*1250**2/(1500*3000),'land_height_q05_q50_q95_max_m':np.r_[np.percentile(vals,[5,50,95]),vals.max()].tolist() if n else None,'coastal_lowland_fraction':float(np.mean((co<=20)&(vals<=300))) if n else None,'coastal_lowland_count':int(np.count_nonzero((co<=20)&(vals<=300)))}
   v['neighborhood'][str(r0)]=data;rows.append({'terrain':name,'site_id':q['id'],'group':q['group'],'role':q['role'],'radius_world_km':r0,'native_land':v['native_land'],'fixed_native_z_m':z,'land_n':n,'coastal_lowland_fraction':data['coastal_lowland_fraction'],'height_q50_m':data['land_height_q05_q50_q95_max_m'][1] if n else None})
  points.append(v)
 groups=[]
 for group in sorted({q['group'] for q in points}):
  pts=[q for q in points if q['group']==group];c,m=[next(q for q in pts if q['role']==k) for k in ['coastal','highland']];it=next(q for q in pts if q['role'] not in ['coastal','highland'])
  def coast(q):return q['D_coastline_distance_km']<=20 and q['native_height_m']<=300 if q['native_land'] else None
  def gap(a,b,k):return a[k]-b[k] if a[k] is not None and b[k] is not None else None
  def gtest(d,t):return d>=t if d is not None else None
  ng={'coast':coast(c),'highland_vs_coast':gtest(gap(m,c,'native_height_m'),150),'ridge_vs_interior':gtest(gap(m,it,'native_height_m'),100),'interior_role':it['D_coastline_distance_km']-c['D_coastline_distance_km']>=10 if it['role']=='interior' else coast(it)}
  cg={'highland_vs_coast':gtest(gap(m,c,'coarse_mean_land_height_m'),150),'ridge_vs_interior':gtest(gap(m,it,'coarse_mean_land_height_m'),100)}
  core=all(ng[k] is True for k in ['coast','highland_vs_coast','interior_role']);complete=len({q['coarse_cell_id'] for q in pts if q['point_usable']})==3 and len({q['monthly_series_signature'] for q in pts})==3
  rr={}
  for r0 in ['5','15','30']:
   def med(q):d=q['neighborhood'][r0]['land_height_q05_q50_q95_max_m'];return d[1] if d is not None else None
   C,M,I=map(med,[c,m,it]);rr[r0]={'coast_lowland_fraction':c['neighborhood'][r0]['coastal_lowland_fraction'],'coast_lowland_count':c['neighborhood'][r0]['coastal_lowland_count'],'median_heights_by_role_m':[C,M,I],'median_highland_minus_coast_m':M-C if M is not None and C is not None else None,'median_ridge_minus_third_m':M-I if M is not None and I is not None else None}
  groups.append({'group':group,'native_role_checks':ng,'coarse_role_checks':cg,'native_core_proxy':core,'complete_group_resolution':complete,'core_and_resolvable':core and complete,'neighborhood_role_proxy':rr,'native_heights':[c['native_height_m'],m['native_height_m'],it['native_height_m']],'source_GMT_heights':[c['Earth_GMT_6min_height_m'],m['Earth_GMT_6min_height_m'],it['Earth_GMT_6min_height_m']]})
  table.append({'terrain':name,'group':group,**ng,'native_core':core,'core_and_resolvable':core and complete,'5km_coastal_lowland_count':rr['5']['coast_lowland_count'],'15km_coastal_lowland_count':rr['15']['coast_lowland_count'],'30km_coastal_lowland_count':rr['30']['coast_lowland_count'],'15km_median_highland_minus_coast':rr['15']['median_highland_minus_coast_m'],'15km_median_ridge_minus_third':rr['15']['median_ridge_minus_third_m']})
 res['terrains'][name]={'height_sha256':arrsha(h),'checks':checks,'changed_from_D_cells':int(np.count_nonzero(h!=D)),'native_core_groups':sum(q['native_core_proxy'] for q in groups),'native_core_and_resolvable_groups':sum(q['core_and_resolvable'] for q in groups),'points':points,'groups':groups}
# Exact physical horizontal sphere distance of all land-land edges that touch height change, common support.
def eids(mask):
 edges=[]
 for dr,dc in [(1,0),(0,1)]:
  r,c=np.where(mask|np.roll(mask,(-dr,-dc),axis=(0,1)));r2=r+dr;c2=(c+dc)%3000;k=r2<1500;r,c,r2,c2=r[k],c[k],r2[k],c2[k];k=l[r,c]&l[r2,c2];edges.append(np.c_[r[k]*3000+c[k],r2[k]*3000+c2[k]])
 return np.concatenate(edges)
def sl(ids,z):
 ds=np.linalg.norm(xyz_ids(ids[:,0])-xyz_ids(ids[:,1]),axis=1);m=arc(ds)*1000;return np.abs(z.ravel()[ids[:,0]].astype(float)-z.ravel()[ids[:,1]])/m*100
def edgecomp(tag,mask,phases):
 ed=eids(mask);s={k:sl(ed,Z[k]) for k in phases};stats={k:{'p95':float(np.percentile(v,95)),'p99':float(np.percentile(v,99)),'maximum':float(v.max()),'above_pct_counts':{str(t):int(np.sum(v>t)) for t in [10,20,40,60,100]}} for k,v in s.items()};delta={k:{'count_worse_D':int(np.sum(v>s['D']+1e-9)),'max_positive_delta_D':float(np.max(v-s['D']))} for k,v in s.items() if k!='D'}
 res['edge_comparisons'][tag]={'edge_count':len(ed),'stats':stats,'delta':delta}
edgecomp('D-E_changed_edge_support',D!=E,['D','E'])
if 'F' in Z:
 edgecomp('D-F_changed_edge_support',D!=Z['F'],['D','F'])
 edgecomp('union_E_F_changed_edge_support',(D!=E)|(D!=Z['F']),['D','E','F'])
if 'K' in Z:
 edgecomp('union_F_K_changed_edge_support',(D!=F)|(D!=Z['K']),['D','E','F','K'])
 edgecomp('F-K_changed_edge_support',F!=Z['K'],['D','F','K'])
res['warnings']='Fixed points not relocated. 5/15/30 km circle quantities are terrain diagnostics on original coordinates; not new formal gates. Heights at grid/source resolution not actual local observed relief. Percent slopes refer native land-land geometric edge only, not traversable roads.'
(o/'terrain-audit.json').write_text(json.dumps(res,indent=2)+'\n')
for f,r in [('terrain-groups.csv',table),('terrain-neighborhoods.csv',rows)]:
 with (o/f).open('w',encoding='utf-8-sig',newline='') as fp:wr=csv.DictWriter(fp,fieldnames=list(r[0]));wr.writeheader();wr.writerows(r)
for k,v in res['terrains'].items():print(k,v['checks'],v['native_core_groups'],v['native_core_and_resolvable_groups'])
print(res['edge_comparisons'])
