#!/usr/bin/env python3
import argparse,json,csv,calendar,hashlib,math
from pathlib import Path
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from PIL import Image,ImageDraw
p=argparse.ArgumentParser();p.add_argument('--earth-land',type=Path,required=True,help='R03 pinned ne_110m_land.geojson');p.add_argument('--data',type=Path,default=Path(__file__).parent);a=p.parse_args();D=a.data
def read(p):return json.loads(p.read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
raw=read(D/'retrieval-manifest.json');sites={x['id']:x for x in read(D/'sites.json')}
assert sha(a.earth_land.read_bytes())=='9e0729ee253ca7d7a5c4ae9395fb1902264c5377c52e224d13dd85010e2835d9'
# Same rasterization as R03 before authored cut/expansion. This is coarse source 1:110m classification,
# not modern satellite shoreline/official land type. Distance measured to nearest opposite raster sample.
W,H=3000,1500
def xy(lon,lat):return ((lon+180)/360*W,(1-np.sin(np.radians(lat)))*H/2)
im=Image.new('L',(W,H),0);dr=ImageDraw.Draw(im)
for f in read(a.earth_land)['features']:
 for i,q in enumerate(f['geometry']['coordinates']):dr.polygon([xy(*t) for t in q],fill=1 if i==0 else 0)
land=np.asarray(im,dtype=bool).copy()
def xyz(lo,la):
 x=np.radians(lo);y=np.radians(la);return np.stack([np.cos(y)*np.cos(x),np.cos(y)*np.sin(x),np.sin(y)],axis=-1)
def coasttree(mask):
 # Include periodic neighbors in x; no polar wrapping.
 y,x=np.where(mask);return cKDTree(xyz(x/W*360-180,np.degrees(np.arcsin(1-2*y/H))))
shore=ndimage.maximum_filter(land,size=3,mode=('nearest','wrap'))!=ndimage.minimum_filter(land,size=3,mode=('nearest','wrap'))
trees={True:coasttree(shore&land),False:coasttree(shore&~land)}
def classify(lo,la):
 x,y=xy(lo,la);ii=int(np.clip(np.rint(y),0,H-1));jj=int(np.rint(x))%W
 is_land=bool(land[ii,jj]);ch=float(trees[not is_land].query(xyz(lo,la))[0]);dist=2*6371*math.asin(min(1,ch/2))
 return {'R03_source_land_at_nearest_grid_point':is_land,'opposite_raster_sample_distance_km':dist,'shoreline_caution':dist<100,'nearest_source_raster_row_col':[ii,jj]}
months=['JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC']
days={m:sum(calendar.monthrange(y,i+1)[1] for y in range(2001,2021))/20 for i,m in enumerate(months)}
ss={'MAM':['MAR','APR','MAY'],'JJA':['JUN','JUL','AUG'],'SON':['SEP','OCT','NOV'],'DJF':['DEC','JAN','FEB']}
par=['T2M','RH2M','PRECTOTCORR','WS10M','WD10M'];units={'T2M':'C','RH2M':'%','PRECTOTCORR':'mm/day','WS10M':'m/s','WD10M':'Degrees'}
checks=[];rows=[];csvrows=[]
for r in raw:
 site=sites[r['id']];lo,la=site['earth_lon_lat'];c=classify(lo,la);row={**site,'coastline_QA':c,'status':r['status'],'request_url':r['request_url'],'quality_flags':[],'seasonal':None,'annual':None}
 if not c['R03_source_land_at_nearest_grid_point']:row['quality_flags'].append('R03 Earth source point ocean_or_inland_water: not a verified land-climate anchor; do not substitute or snap')
 if c['shoreline_caution']:row['quality_flags'].append('coastal_or_waterbody proximity in coarse 1:110m raster; actual NASA resolution may mix land and sea')
 if site['kind']!='W110_fixed_anchor_R03_continuous_source':row['quality_flags'].append('named local motif point only; not country mean and not mapped W110 anchor')
 if r['status']!='received':row['quality_flags'].append('API unavailable; numerical data absent');rows.append(row);continue
 b=(D/r['raw_path']).read_bytes();assert sha(b)==r['response_sha256'];x=json.loads(b);v=x['properties']['parameter'];meta=x['header'];fill=meta['fill_value']
 for k in par:
  if k not in v:row['quality_flags'].append('parameter absent: '+k)
  elif x['parameters'][k]['units']!=units[k]:row['quality_flags'].append('unexpected unit: '+k+'; not aggregated')
  else:
   valid=lambda m:m in v[k] and isinstance(v[k][m],(float,int)) and math.isfinite(v[k][m]) and v[k][m]!=fill
   if not all(valid(m) for m in months):row['quality_flags'].append('missing month or fill value: '+k)
 def vv(k,m):
  if k not in v or x['parameters'][k]['units']!=units[k]:return None
  y=v[k].get(m);return float(y) if isinstance(y,(int,float)) and math.isfinite(y) and y!=fill else None
 def seasonal(ms):
  ans={}
  for k in par:
   d=np.array([days[m] for m in ms]);a=[vv(k,m) for m in ms]
   if any(m is None for m in a):ans[k]=None;continue
   a=np.array(a)
   if k=='PRECTOTCORR':ans['precip_total_mm']=float(a@d);ans['precip_daily_mean_mm_day']=float(a@d/d.sum())
   elif k=='WD10M':
    t=np.radians(a);X=np.average(np.cos(t),weights=d);Y=np.average(np.sin(t),weights=d);coh=float(np.hypot(X,Y))
    ans['WD10M_circular_degree_day_weighted']=float(np.degrees(np.arctan2(Y,X))%360) if coh>1e-8 else None;ans['WD10M_month_direction_coherence']=coh;ans['WD10M_aggregation_limit']='circular average of monthly direction averages; not daily vector mean'
   else:ans[k]=float(a@d/d.sum())
  # POWER WD10M is FROM clockwise north. Use monthly products only as proxy of a vector.
  speed=[vv('WS10M',m) for m in ms];direction=[vv('WD10M',m) for m in ms]
  if all(v is not None for v in speed+direction):
   d=np.array([days[m] for m in ms]);t=np.radians(direction);s=np.array(speed)
   ans['wind_toward_east_proxy_m_s']=float(np.average(-s*np.sin(t),weights=d));ans['wind_toward_north_proxy_m_s']=float(np.average(-s*np.cos(t),weights=d))
   ans['wind_proxy_limit']='meteorological FROM clockwise north converted to toward components; speed*direction from separate monthly means, not mean instantaneous vector'
  return ans
 annual=seasonal(months);row['annual']=annual;row['seasonal']={k:seasonal(ms) for k,ms in ss.items()};row['source_metadata']=meta;row['parameter_metadata']=x['parameters'];row['source_elevation_m_reported']=x['geometry']['coordinates'][2] if len(x['geometry']['coordinates'])>2 else None;row['api_annual_values']={k:vv(k,'ANN') for k in par};row['raw_path']=r['raw_path'];row['raw_sha256']=r['response_sha256']
 if 'January 2001 - December 2020' not in meta['range']:row['quality_flags'].append('unexpected reference period')
 if not any('missing' in k or 'absent' in k or 'unexpected' in k for k in row['quality_flags']):
  precip=sum(v['precip_total_mm'] for v in row['seasonal'].values());checks.append({'id':r['id'],'season_precip_sum_exact':abs(precip-annual['precip_total_mm'])<1e-9,'RH_pct_bounded':all(0<=vv('RH2M',m)<=100 for m in months),'precip_nonnegative':all(vv('PRECTOTCORR',m)>=0 for m in months),'wind_nonnegative':all(vv('WS10M',m)>=0 for m in months),'wind_direction_degree_range':all(0<=vv('WD10M',m)<=360 for m in months),'response_coordinates_match':max(abs(x['geometry']['coordinates'][j]-r['requested_lon_lat'][j]) for j in [0,1])<.00051})
 rows.append(row)
 for name,v in row['seasonal'].items():
  csvrows.append({'id':r['id'],'season_northern':name,'type':site['kind'],'earth_lon':lo,'earth_lat':la,'source_land_flag':c['R03_source_land_at_nearest_grid_point'],'coastline_caution':c['shoreline_caution'],'source_elevation_m':row['source_elevation_m_reported'],'T2M_mean_C':v.get('T2M'),'RH2M_mean_pct':v.get('RH2M'),'precip_total_mm_earth_season':v.get('precip_total_mm'),'WS10M_mean_m_s':v.get('WS10M'),'WD10M_circular_monthly_mean_deg':v.get('WD10M_circular_degree_day_weighted'),'WD10M_monthly_coherence':v.get('WD10M_month_direction_coherence'),'wind_toward_east_proxy_m_s':v.get('wind_toward_east_proxy_m_s'),'wind_toward_north_proxy_m_s':v.get('wind_toward_north_proxy_m_s')})
(D/'seasonal-reference.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n')
if csvrows:
 with (D/'seasonal-reference.csv').open('w',encoding='utf-8-sig',newline='') as fh:
  q=csv.DictWriter(fh,fieldnames=list(csvrows[0]));q.writeheader();q.writerows(csvrows)
summary={'status':'actual source JSON only; Earth ref climatology not LIVS model-year equivalence; no target threshold assigned','site_count':len(rows),'retrieved_count':sum(r['status']=='received' for r in rows),'quality_land_anchors_count':sum(r['kind']=='W110_fixed_anchor_R03_continuous_source' and r['coastline_QA']['R03_source_land_at_nearest_grid_point'] for r in rows),'non_land_anchors':[r['id'] for r in rows if r['kind']=='W110_fixed_anchor_R03_continuous_source' and not r['coastline_QA']['R03_source_land_at_nearest_grid_point']],'near_coast_anchors':[r['id'] for r in rows if r['kind']=='W110_fixed_anchor_R03_continuous_source' and r['coastline_QA']['shoreline_caution']],'days_in_mean_month':days,'seasonal_frame':'Northern hemisphere MAM,JJA,SON,DJF; southern sites retain months, local spring/autumn swapped. Precip totals on Earth calendar only. No direct game time conversion.','source_land_raster_decoded_SHA256':sha(land.tobytes()),'source_land_geojson_sha256':sha(a.earth_land.read_bytes()),'checks':checks,'checks_all_pass':all(all(v for k,v in x.items() if k!='id') for x in checks)}
(D/'quality-review.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False))
