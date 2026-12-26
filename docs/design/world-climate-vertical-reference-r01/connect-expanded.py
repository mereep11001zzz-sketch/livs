"""Connect added NASA POWER reference points to fixed LIVS D and candidate climate arrays; no fit."""
import pathlib,sys,json,hashlib,math,numpy as np
from scipy.optimize import root
from scipy.spatial import cKDTree
S=pathlib.Path(sys.argv[1]);P=pathlib.Path(sys.argv[2]);D=pathlib.Path(sys.argv[3]);R=pathlib.Path(sys.argv[4]);out=pathlib.Path(sys.argv[5]);cases={x.split(':',1)[0]:pathlib.Path(x.split(':',1)[1]) for x in sys.argv[6:]}
refs=json.load(open(R));H,W=1500,3000;CH,CW=300,600;radius=1250.;seasons=['MAM','JJA','SON','DJF'];days=np.array([92.,92.,91.,90.25])
def forward(xy):
 x,y=xy
 return np.array([(x+.035*np.sin(np.pi*y*1.4)+.035*np.cos(np.pi*x-y*2)*(1-y*y)+.009*np.sin(3*np.pi*x+y*2)*(1-y*y)+1)%2-1,y+(1-y*y)*(.038*np.sin(np.pi*x+y*1.5)-.025*np.cos(2*np.pi*x-y*2)+.008*np.sin(3*np.pi*x+y*2))])
def inverse(lo,la,au=False):
 target=np.array([lo/180,math.sin(math.radians(la))]);f=lambda xy:np.r_[(forward(xy)[0]-target[0]+1)%2-1,forward(xy)[1]-target[1]]
 sol=root(f,target);assert sol.success and np.max(np.abs(f(sol.x)))<1e-7;x,y=sol.x
 if au:x-=2*475/W;y-=2*32/H
 return ((x+1)%2-1)*180,math.degrees(math.asin(np.clip(y,-1,1)))
def index(lo,la):return int(np.clip((1-math.sin(math.radians(la)))*H/2,0,H-1)),int((lo+180)/360*W)%W
def xyz(lo,la):
 a,b=np.radians(lo),np.radians(la);return np.stack([np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)],axis=-1)
e=np.load(S/'elevation-candidate.npz');h=e['height_m'].copy();z=np.load(S/'island-patch.npz');r0,r1,c0,c1=z['crop'];h[r0:r1,c0:c1]=z['height_m'];z=np.load(S/'terrain-C-patch.npz');h[z['rows'],z['cols']]=z['height_m'];z=np.load(P);h.ravel()[z['cell_id']]=z['height_m'];assert hashlib.sha256(h.tobytes()).hexdigest()=='c190ef4dce6cdb4a780e3579ec3ee37e60656226a87c62f5df72ffd5205463ff'
t=np.load(S/'combined-land-topology.npz');land=t['landmask'];ocean=t['largest_ocean_4near'];owner=np.load(S/'territorial-allocation-W108.npz')['territorial_index_candidate'];L=land.reshape(CH,5,CW,5).mean((1,3));hc=np.where(land,h,0).reshape(CH,5,CW,5).mean((1,3))/np.maximum(L,1e-12)
# Closest ocean sample from coast edge only, exact native cells; not nav distance.
from scipy.ndimage import maximum_filter
edge=ocean&maximum_filter(land,size=3,mode=('nearest','wrap'));ey,ex=np.where(edge);tree=cKDTree(xyz((ex+.5)*360/W-180,np.degrees(np.arcsin(1-2*(ey+.5)/H))))
sites=[]
for r in refs:
 au=r.get('group')=='AUSTRALIA' or r.get('design_motif_continent')=='C6';lo,la=r.get('livs_lon_lat') or inverse(*r['earth_lon_lat'],au);i,j=index(lo,la)
 if r.get('native_cell_id') is not None: i,j=divmod(int(r['native_cell_id']),W)
 earth_land=r.get('coastline_QA',{}).get('R03_source_land_at_nearest_grid_point');q=r.get('seasonal');valid=bool(earth_land and land[i,j] and L[i//5,j//5]>=.5 and q and all(q.get(k,{}).get('precip_total_mm') is not None for k in seasons))
 dist=float(tree.query(xyz(lo,la))[0]);dist=2*radius*math.asin(min(1,dist/2))
 meta={'id':r['id'],'label':r.get('label',r['id']),'group':r.get('group',r.get('kind','reference')),'source_set':r.get('source_set','unknown'),'monthly_series_signature':r.get('monthly_series_signature'),'role':r.get('role','point'),'kind':r['kind'],'earth_lon_lat':r['earth_lon_lat'],'livs_lon_lat':[lo,la],'native_cell_id':int(i*W+j),'coarse_cell_id':int(i//5*CW+j//5),'D_native_land':bool(land[i,j]),'D_native_h_m':int(h[i,j]) if land[i,j] else None,'coarse_land_fraction':float(L[i//5,j//5]),'D_coastline_distance_km':dist,'Earth_reference_land':earth_land,'Earth_coastal_caution':r.get('coastline_QA',{}).get('shoreline_caution'),'Earth_MERRA2_grid_elevation_m':r.get('source_elevation_m_reported'),'territorial_index':int(owner[i,j]),'actual_data_available':bool(q),'point_usable':valid,'source_sha256':r.get('raw_sha256'),'source_quality_flags':r.get('quality_flags',[]),'R04_Australia_shift':bool(au)}
 if q:
  meta['Earth_reference_P_mm']=[q[k].get('precip_total_mm') for k in seasons];meta['Earth_reference_T_C']=[q[k].get('T2M') for k in seasons];meta['Earth_reference_RH_pct']=[q[k].get('RH2M') for k in seasons];meta['Earth_wind_proxy_e']=[q[k].get('wind_toward_east_proxy_m_s') for k in seasons];meta['Earth_wind_proxy_n']=[q[k].get('wind_toward_north_proxy_m_s') for k in seasons]
 sites.append(meta)
Rrows=[]
for name,path in cases.items():
 z=np.load(path);assert np.array_equal(L,z['land_fraction']);A={k:z[k] for k in ['precip','temperature','land_temperature','wind_e','wind_n']}
 for r in sites:
  i,j=divmod(r['native_cell_id'],W);y,x=divmod(r['coarse_cell_id'],CW);p=A['precip'][:,y,x];t=A['land_temperature'][:,y,x]-.006*(h[i,j]-hc[y,x]) if land[i,j] else A['temperature'][:,y,x]
  u=A['wind_e'][:,y,x];v=A['wind_n'][:,y,x];a={'case':name,'id':r['id'],'source_set':r['source_set'],'P_model_mm':p.tolist(),'T_model_C':t.tolist(),'wind_e':u.tolist(),'wind_n':v.tolist(),'diagnostic':None}
  if r['point_usable']:
   rp=np.array(r['Earth_reference_P_mm']);rt=np.array(r['Earth_reference_T_C']);mae=float(np.mean(np.abs(p/p.sum()-rp/rp.sum()))) if rp.sum()>0 and p.sum()>0 else None
   a['diagnostic']={'season_P_fraction_mae':mae,'rainiest_season_match':bool(np.argmax(p)==np.argmax(rp)),'driest_season_match':bool(np.argmin(p)==np.argmin(rp)),'season_T_anomaly_MAE_C':float(np.mean(np.abs((t-t.mean())-(rt-np.average(rt,weights=days)))))}
  Rrows.append(a)
groups=[]
for group in sorted({r['group'] for r in sites}):
 q=[r for r in sites if r['group']==group];valid=[r for r in q if r['point_usable']];uniq=len(set(r['coarse_cell_id'] for r in valid));ids=[r['id'] for r in q]
 summary={'group':group,'ids':ids,'n':len(q),'valid_points':len(valid),'distinct_valid_coarse_cells':uniq,'all_distinct_and_valid':len(q)==len(valid)==uniq,'distinct_Earth_climate_series':len({r.get('monthly_series_signature') or str(r.get('Earth_reference_P_mm',[])+r.get('Earth_reference_T_C',[])+r.get('Earth_reference_RH_pct',[])) for r in q if r['actual_data_available']})}
 if len(q)>1:
  summary['role_geometry']={r['role']:{'Earth_grid_height':r['Earth_MERRA2_grid_elevation_m'],'D_height':r['D_native_h_m'],'D_coast_km':r['D_coastline_distance_km'],'point_usable':r['point_usable']} for r in q}
  summary['case_diagnostics']=[]
  for name in cases:
   qq=[a for a in Rrows if a['case']==name and a['id'] in ids and a['diagnostic']];p=[a['diagnostic']['season_P_fraction_mae'] for a in qq if a['diagnostic']['season_P_fraction_mae'] is not None]
   summary['case_diagnostics'].append({'case':name,'n':len(p),'mean_P_fraction_mae':float(np.mean(p)) if p else None,'rainiest_matches':sum(a['diagnostic']['rainiest_season_match'] for a in qq)})
 groups.append(summary)
general=[]
for name in cases:
 for ss in sorted({r['source_set'] for r in sites}):
  q=[a['diagnostic'] for a in Rrows if a['case']==name and a['source_set']==ss and a['diagnostic'] and a['diagnostic']['season_P_fraction_mae'] is not None]
  general.append({'case':name,'source_set':ss,'n':len(q),'mean_P_fraction_mae':float(np.mean([a['season_P_fraction_mae'] for a in q])) if q else None,'peak_matches':sum(a['rainiest_season_match'] for a in q),'dry_matches':sum(a['driest_season_match'] for a in q)})
report={'scope':'Unique additional Earth reference points; no new climate run or fit. Valid matched land point diagnostic excludes water and low land fraction. Roles are geometry checks, not guaranteed by coarse data. All original W113 exclusions retained.','sites':sites,'results':Rrows,'groups':groups,'overall':general};out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('points',len(sites),'usable',sum(r['point_usable'] for r in sites),'groups all-distinct-valid',sum(g['all_distinct_and_valid'] for g in groups),'groups',len(groups));print(general)
