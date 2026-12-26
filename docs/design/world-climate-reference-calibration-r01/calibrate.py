"""External comparison, not a climate fit. Read exact NASA POWER monthly/season values and pinned LIVS outputs."""
import sys,pathlib,json,math,hashlib,numpy as np
from scipy.optimize import root
s=pathlib.Path(sys.argv[1]);surface=pathlib.Path(sys.argv[2]);out=pathlib.Path(sys.argv[3]);D_PATCH=pathlib.Path(sys.argv[4]);case_paths={x.split(':',1)[0]:pathlib.Path(x.split(':',1)[1]) for x in sys.argv[5:]};R=1250.;H,W=1500,3000;CH,CW=300,600
refs=json.load(open(surface/'seasonal-reference.json'));regions={x['id']:x for x in json.load(open(s/'calibration-review.json'))['candidate']};held={'C1-I','C2-S','C3-D','C4-W','C5-S','C6-E','C7-C'}
seasons=['MAM','JJA','SON','DJF'];days=np.array([92.,92.,91.,90.25])
def forward(xy):
 x,y=xy
 a=(x+.035*np.sin(np.pi*y*1.4)+.035*np.cos(np.pi*x-y*2)*(1-y*y)+.009*np.sin(3*np.pi*x+y*2)*(1-y*y)+1)%2-1
 b=y+(1-y*y)*(.038*np.sin(np.pi*x+y*1.5)-.025*np.cos(2*np.pi*x-y*2)+.008*np.sin(3*np.pi*x+y*2))
 return np.array([a,b])
def inverse(lo,la):
 target=np.array([lo/180,math.sin(math.radians(la))])
 f=lambda xy:np.r_[(forward(xy)[0]-target[0]+1)%2-1,forward(xy)[1]-target[1]]
 sol=root(f,target);assert sol.success and np.max(np.abs(f(sol.x)))<1e-7
 return ((sol.x[0]+1)%2-1)*180,math.degrees(math.asin(np.clip(sol.x[1],-1,1)))
def index(lo,la):
 return int(np.clip((1-math.sin(math.radians(la)))*H/2,0,H-1)),int((lo+180)/360*W)%W
z=np.load(s/'elevation-candidate.npz');height=z['height_m'].copy();t=np.load(s/'island-patch.npz');r0,r1,c0,c1=t['crop'];height[r0:r1,c0:c1]=t['height_m'];t=np.load(s/'terrain-C-patch.npz');height[t['rows'],t['cols']]=t['height_m'];t=np.load(D_PATCH);height.ravel()[t['cell_id']]=t['height_m']
assert hashlib.sha256(height.tobytes()).hexdigest()=='c190ef4dce6cdb4a780e3579ec3ee37e60656226a87c62f5df72ffd5205463ff'
land=np.load(s/'combined-land-topology.npz')['landmask'];owner=np.load(s/'territorial-allocation-W108.npz')['territorial_index_candidate'];L=land.reshape(CH,5,CW,5).mean((1,3));h=np.where(land,height,0).reshape(CH,5,CW,5).mean((1,3))/np.maximum(L,1e-12);Y,X=np.meshgrid(np.degrees(np.arcsin(1-2*(np.arange(CH)+.5)/CH)),(np.arange(CW)+.5)*360/CW-180,indexing='ij')
Q=[]
for r in refs:
 id=r['id'];lo,la=r['livs_lon_lat'] if r.get('livs_lon_lat') else inverse(*r['earth_lon_lat']);i,j=index(lo,la)
 group='calibration_candidate' if id in regions and id not in held else 'external_holdout'
 earth_land=r['coastline_QA']['R03_source_land_at_nearest_grid_point'];usable=bool(earth_land and land[i,j] and L[i//5,j//5]>=.5 and r.get('seasonal') and all(r['seasonal'][k].get('precip_total_mm') is not None and r['seasonal'][k].get('T2M') is not None for k in seasons))
 note=[]
 if not earth_land:note.append('Earth R03 raster is nonland')
 if not land[i,j]:note.append('LIVS exact native point is nonland; not snapped')
 if L[i//5,j//5]<.5:note.append('LIVS coarse point is less than half land')
 if not r.get('seasonal'):note.append('reference unavailable')
 a={'id':id,'group':group,'earth_lon_lat':r['earth_lon_lat'],'livs_lon_lat':[lo,la],'native_cell_id':i*W+j,'coarse_cell_id':i//5*CW+j//5,'native_land':bool(land[i,j]),'coarse_land_fraction':float(L[i//5,j//5]),'D_terrain_m':int(height[i,j]) if land[i,j] else None,'allocated_territory_index':int(owner[i,j]),'earth_R03_land':bool(earth_land),'earth_coastal_caution':r['coastline_QA']['shoreline_caution'],'usable_land_point':usable,'notes':note}
 if r.get('seasonal'):
  a['reference_P_earth_mm']=[r['seasonal'][k].get('precip_total_mm') for k in seasons];a['reference_T_C']=[r['seasonal'][k].get('T2M') for k in seasons];a['reference_RH_pct']=[r['seasonal'][k].get('RH2M') for k in seasons];a['reference_wind_proxy_e']=[r['seasonal'][k].get('wind_toward_east_proxy_m_s') for k in seasons];a['reference_wind_proxy_n']=[r['seasonal'][k].get('wind_toward_north_proxy_m_s') for k in seasons]
 Q.append(a)
def scores(P,T,U,V,a):
 refp=np.array(a['reference_P_earth_mm']);reft=np.array(a['reference_T_C']);refU=np.array(a['reference_wind_proxy_e']);refV=np.array(a['reference_wind_proxy_n'])
 p=P/P.sum();r=refp/refp.sum();T0=T-T.mean();t0=reft-np.average(reft,weights=days)
 angle=[]
 for x,y,u,v in zip(U,V,refU,refV):
  angle.append(float(np.degrees(np.arccos(np.clip((x*u+y*v)/(np.hypot(x,y)*np.hypot(u,v)),-1,1)))) if np.hypot(x,y)>.1 and np.hypot(u,v)>.1 else None)
 return {'season_P_fraction_mae':float(np.mean(np.abs(p-r))),'peak_season_matches':bool(np.argmax(p)==np.argmax(r)),'dry_season_matches':bool(np.argmin(p)==np.argmin(r)),'season_T_anomaly_mae_C':float(np.mean(np.abs(T0-t0))),'T_amplitude_difference_C':float(np.ptp(T)-np.ptp(reft)),'wind_direction_proxy_error_deg':angle}
result=[]
for name,path in case_paths.items():
 z=np.load(path);P=z['precip'];T=z['temperature'];TL=z['land_temperature'];U=z['wind_e'];V=z['wind_n'];assert np.array_equal(L,z['land_fraction'])
 for a in Q:
  id=a['id'];i,j=divmod(a['native_cell_id'],W);ii,jj=divmod(a['coarse_cell_id'],CW)
  p=P[:,ii,jj];t=TL[:,ii,jj]-.006*(height[i,j]-h[ii,jj]) if land[i,j] else T[:,ii,jj];u=U[:,ii,jj];v=V[:,ii,jj]
  row={'case':name,'id':id,'group':a['group'],'point_P_model_mm':p.tolist(),'point_T_C':t.tolist(),'point_wind_e':u.tolist(),'point_wind_n':v.tolist(),'point_usable':a['usable_land_point'],'point_diagnostic':scores(p,t,u,v,a) if a['usable_land_point'] else None}
  if id in regions:
   q=regions[id];lo,la=q['lon_lat'];dist=2500*np.arcsin(np.clip(np.sqrt(np.sin(np.radians(Y-la)/2)**2+np.cos(np.radians(Y))*np.cos(np.radians(la))*np.sin(np.radians(X-lo)/2)**2),0,1));mask=(dist<=q['radius_km'])&(L>=.5)
   av=lambda A:np.array([np.average(x[mask],weights=L[mask]) for x in A])
   p,t,u,v=av(P),av(T),av(U),av(V)
   row.update({'circle_P_model_mm':p.tolist(),'circle_T_mixed_C':t.tolist(),'circle_wind_e':u.tolist(),'circle_wind_n':v.tolist(),'circle_diagnostic':scores(p,t,u,v,a) if a['earth_R03_land'] and a.get('reference_P_earth_mm') and all(x is not None for x in a['reference_P_earth_mm']+a['reference_T_C']) else None})
  result.append(row)
summary=[]
for name in case_paths:
 for group in ('calibration_candidate','external_holdout'):
  for k in ('point_diagnostic','circle_diagnostic'):
   items=[r[k] for r in result if r['case']==name and r['group']==group and r.get(k)]
   if not items:continue
   summary.append({'case':name,'group':group,'metric':k,'n':len(items),'mean_P_fraction_mae':float(np.mean([v['season_P_fraction_mae'] for v in items])),'peak_season_matches':sum(v['peak_season_matches'] for v in items),'dry_season_matches':sum(v['dry_season_matches'] for v in items),'mean_T_anomaly_mae_C':float(np.mean([v['season_T_anomaly_mae_C'] for v in items]))})
report={'reference_source_SHA256':hashlib.sha256((surface/'seasonal-reference.json').read_bytes()).hexdigest(),'pinned_D_height_SHA256':hashlib.sha256(height.tobytes()).hexdigest(),'sites':Q,'results':result,'summary':summary,'scope':'Reference climatology comparison only. Model-year absolute precipitation not directly calibrated. No fitted parameters, thresholds or adoption. Point and circle scores not combined.'};(out/'reference-model-comparison.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print([(q['id'],q['group'],q['usable_land_point'],q['allocated_territory_index']) for q in Q]);print(summary)
