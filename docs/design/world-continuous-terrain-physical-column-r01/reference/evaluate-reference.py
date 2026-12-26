#!/usr/bin/env python3
"""W116 read-only fixed W114 references, geography vs resolution diagnostics; W110 broad validation."""
import argparse,json,hashlib,csv,math
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=Path(__file__).parent);p.add_argument('cases',nargs='+',help='name:climate-directory[:native-height-bin]');a=p.parse_args();o=a.out
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def arrsha(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
w114=Path('/tmp/livs-w114-root/expanded-model-reference.json');w113=Path('/tmp/livs-w113-root/reference-model-comparison.json');broadp=Path('/tmp/livs-w113-regions/regional-verification.json')
s=Path('/tmp/livs-w110-shared');geop=Path('/tmp/livs-w114-surface-expanded/seasonal-reference.json')
w=read(w114);old=read(w113);sites=[x for x in w['sites'] if x['source_set']=='expanded'];geo={x['id']:x for x in read(geop)}
assert len(sites)==36
hold={'DHOFAR','LEVANT','MONSOON-GHATS','CASCADES','AUSTRALIA','JAPAN'}
cal={'HAJAR','UAE','MED','MONSOON-BAY','ANDES','NAMIB'}
assert set(q['group'] for q in sites)==hold|cal and not hold&cal
t=np.load(s/'combined-land-topology.npz');land=t['landmask'];ocean=t['largest_ocean_4near'];owner=np.load(s/'territorial-allocation-W108.npz')['territorial_index_candidate'];L=land.reshape(300,5,600,5).mean((1,3))
baseh=Path('/tmp/livs-w111-terrain-work/D-height_m.bin')
D=np.fromfile(baseh,dtype='<i2').reshape(1500,3000);assert arrsha(D)=='c190ef4dce6cdb4a780e3579ec3ee37e60656226a87c62f5df72ffd5205463ff'
bd=read(broadp)['comparison'][0]['broad_17_plus_5'];assert len(bd['sites'])==17 and len(bd['contrasts'])==5
days=np.array([92.,92.,91.,90.25])
def frac(p):
 p=np.array(p,dtype=float);return p/p.sum() if p.sum()>0 else None
def angle(e,n,u,v):
 a=np.stack([e,n],axis=-1);b=np.stack([u,v],axis=-1);den=np.linalg.norm(a,axis=-1)*np.linalg.norm(b,axis=-1)
 return [float(np.degrees(np.arccos(np.clip(np.dot(x,y)/d,-1,1)))) if d>1e-10 else None for x,y,d in zip(a,b,den)]
def point(a,t,u,v,ep,et,ee,en):
 pf=frac(a);rf=frac(ep);return {'P_fraction_MAE':float(np.abs(pf-rf).mean()) if pf is not None and rf is not None else None,'wettest_match':int(np.argmax(a))==int(np.argmax(ep)),'driest_match':int(np.argmin(a))==int(np.argmin(ep)),'T_anomaly_MAE_C':float(np.abs((t-t.mean())-(et-np.average(et,weights=days))).mean()),'wind_angle_deg_per_season':angle(ee,en,u,v)}
def pair(A,B,ra,rb):
 A=np.array(A);B=np.array(B);ra=np.array(ra);rb=np.array(rb);k=(A+B>0)&(ra+rb>0);z=np.abs(A[k]/(A[k]+B[k])-ra[k]/(ra[k]+rb[k]))
 return {'season_relative_share_MAE':float(z.mean()) if len(z) else None,'seasons_defined':int(k.sum()),'model_annual_ratio_A_over_B':float(A.sum()/B.sum()) if B.sum()>0 else None,'Earth_annual_ratio_A_over_B':float(ra.sum()/rb.sum()) if rb.sum()>0 else None,'annual_order_match':bool(np.sign(A.sum()-B.sum())==np.sign(ra.sum()-rb.sum()))}
def getrole(x):return x['role']
output=[];table=[];pointtable=[];baselines={q['case']:q for q in read(broadp)['comparison']}
for spec in a.cases:
 name,di,*hp=spec.split(':');d=Path(di);f=d/'climate-candidate.npz';r=read(d/'review.json');h=np.fromfile(hp[0],dtype='<i2').reshape(1500,3000) if hp else D
 assert sha(f)==r['output_sha256'] and arrsha(h)==r['native_height_sha256']
 Z=np.load(f);assert np.array_equal(Z['land_fraction'],L) and np.array_equal(Z['ocean_fraction'],ocean.reshape(300,5,600,5).mean((1,3))) and np.array_equal(Z['inland_fraction'],(~(land|ocean)).reshape(300,5,600,5).mean((1,3)))
 A={k:Z[k] for k in ['precip','temperature','land_temperature','wind_e','wind_n']}
 hc=np.where(land,h,0).reshape(300,5,600,5).mean((1,3))/np.maximum(L,1e-12)
 points=[]
 for q in sites:
  nr,nc=divmod(q['native_cell_id'],3000);rr,cc=divmod(q['coarse_cell_id'],600);assert (nr//5,nc//5)==(rr,cc) and bool(land[nr,nc])==q['D_native_land'] and int(owner[nr,nc])==q['territorial_index'] and float(L[rr,cc])==q['coarse_land_fraction']
  if land[nr,nc]:assert int(D[nr,nc])==q['D_native_h_m']
  er=geo[q['id']];assert er['raw_sha256']==q['source_sha256'] and er['coastline_QA']['R03_source_land_at_nearest_grid_point']==q['Earth_reference_land'];assert er['earth_lon_lat']==q['earth_lon_lat']
  T=A['land_temperature'][:,rr,cc]-.006*(h[nr,nc]-hc[rr,cc]) if land[nr,nc] else A['temperature'][:,rr,cc];P=A['precip'][:,rr,cc];U=A['wind_e'][:,rr,cc];V=A['wind_n'][:,rr,cc];rp=np.array(q['Earth_reference_P_mm']);rt=np.array(q['Earth_reference_T_C'])
  port={**{k:q[k] for k in ['id','group','role','earth_lon_lat','livs_lon_lat','native_cell_id','coarse_cell_id','monthly_series_signature','territorial_index','coarse_land_fraction','D_coastline_distance_km','Earth_MERRA2_grid_elevation_m','Earth_coastal_caution']},'split':'holdout' if q['group'] in hold else 'diagnostic','native_height_m':int(h[nr,nc]) if land[nr,nc] else None,'coarse_land_mean_height_m':float(hc[rr,cc]) if L[rr,cc]>0 else None,'land_both':bool(land[nr,nc] and q['Earth_reference_land']),'coarse_mixed':bool(0<L[rr,cc]<1),'usable':q['point_usable'],'P_model':P.tolist(),'T_model_native':T.tolist(),'P_Earth':rp.tolist(),'T_Earth':rt.tolist(),'diagnostic':point(P,T,U,V,rp,rt,q['Earth_wind_proxy_e'],q['Earth_wind_proxy_n']) if q['point_usable'] else None}
  if land[nr,nc] and q['role'] in ('coastal','opposite_coastal'):port['native_coastal_role']=(q['D_coastline_distance_km']<=20 and int(h[nr,nc])<=300)
  else:port['native_coastal_role']=None
  points.append(port);pointtable.append({'case':name,'id':port['id'],'group':port['group'],'split':port['split'],'usable':port['usable'],'native_height_m':port['native_height_m'],'coarse_land_fraction':port['coarse_land_fraction'],'P_fraction_MAE':port['diagnostic']['P_fraction_MAE'] if port['diagnostic'] else None})
 groups=[]
 for gn in sorted(hold|cal):
  qs=[q for q in points if q['group']==gn];roles={x['role']:x for x in qs};assert len(qs)==3
  c=roles['coastal'];m=roles['highland'];it=next(q for q in qs if q['role'] not in ['coastal','highland'])
  def gap(a,b,key,minimum):return None if a[key] is None or b[key] is None else bool(a[key]-b[key]>=minimum)
  ng={'coast':c['native_coastal_role'],'highland_vs_coast':gap(m,c,'native_height_m',150),'ridge_vs_interior':gap(m,it,'native_height_m',100),'interior_role':bool(it['D_coastline_distance_km']-c['D_coastline_distance_km']>=10) if it['role']=='interior' else it['native_coastal_role']}
  cg={'highland_vs_coast':gap(m,c,'coarse_land_mean_height_m',150),'ridge_vs_interior':gap(m,it,'coarse_land_mean_height_m',100)}
  eg={'highland_vs_coast':gap(m,c,'Earth_MERRA2_grid_elevation_m',150),'ridge_vs_interior':gap(m,it,'Earth_MERRA2_grid_elevation_m',100)}
  complete_model=len({q['coarse_cell_id'] for q in qs if q['usable']})==3
  complete_source=len({q['monthly_series_signature'] for q in qs})==3
  rolecore=all(ng[k] is True for k in ['coast','highland_vs_coast','interior_role'])
  edges=[]
  for left,right in [(c,m),(c,it),(m,it)]:
   v=left['usable'] and right['usable'] and left['coarse_cell_id']!=right['coarse_cell_id'] and left['monthly_series_signature']!=right['monthly_series_signature']
   edges.append(dict(roles=[left['role'],right['role']],ids=[left['id'],right['id']],source_model_pair_distinct_and_usable=v,climate=pair(left['P_model'],right['P_model'],left['P_Earth'],right['P_Earth']) if v else None))
  valid=[q['diagnostic'] for q in qs if q['diagnostic'] is not None and q['diagnostic']['P_fraction_MAE'] is not None]
  row={'group':gn,'split':'holdout' if gn in hold else 'diagnostic','fixed_ids':[q['id'] for q in qs],'valid_point_n':len(valid),'complete_distinct_model':complete_model,'complete_distinct_source':complete_source,'native_role_checks':ng,'model_coarse_role_checks':cg,'Earth_grid_role_checks':eg,'native_core_role_proxy':rolecore,'native_core_and_resolvable':rolecore and complete_model and complete_source,'model_resolution_lost_native_highland':ng['highland_vs_coast'] is True and cg['highland_vs_coast'] is False,'Earth_grid_height_role_unconfirmed':eg['highland_vs_coast'] is not True,'edge_climate':edges,'mean_point_P_fraction_MAE':float(np.mean([q['P_fraction_MAE'] for q in valid])) if valid else None,'wettest_matches':sum(q['wettest_match'] for q in valid)}
  groups.append(row);table.append({'case':name,'group':gn,'split':row['split'],'valid_point_n':len(valid),'complete_distinct_model':complete_model,'complete_distinct_source':complete_source,'native_core_role_proxy':rolecore,'native_coast':ng['coast'],'native_highland_vs_coast':ng['highland_vs_coast'],'native_interior':ng['interior_role'],'native_ridge':ng['ridge_vs_interior'],'model_coarse_highland':cg['highland_vs_coast'],'Earth_grid_highland':eg['highland_vs_coast'],'mean_point_P_fraction_MAE':row['mean_point_P_fraction_MAE'],'wettest_matches':row['wettest_matches']})
 broad=[]
 for q in bd['sites']:
  ids=np.array(q['coarse_cells']);ww=L.ravel()[ids];P=np.array([np.average(x.ravel()[ids],weights=ww) for x in A['precip']]);T=np.array([np.average(x.ravel()[ids],weights=ww) for x in A['temperature']]);v={'p':float(P.sum()),'p_min':float(P.min()),'warm':float(T.max()),'cold':float(T.min()),'summer_winter_ratio':float(P[1]/max(P[3],.1))};ck={k:lo<=v[k]<=hi for k,(lo,hi) in q['criteria'].items()};broad.append({'id':q['id'],'checks':ck,'passed':all(ck.values()),'values':v})
 by={q['id']:q['values'] for q in broad}
 defs=[('G01 wetter','C1-S','C1-P','p',2.),('C3 tropical wetter','C3-T','C3-D','p',3.),('C6 east wetter','C6-E','C6-D','p',1.5),('C7 coast warmer','C7-C','C7-I','warm',5.),('C4 range colder','C4-P','C4-W','warm',3.)]
 cs=[]
 for key,i,j,k,limit in defs:
  val=by[i][k]/max(by[j][k],.1) if k=='p' else by[i][k]-by[j][k];cs.append({'id':key,'value':val,'threshold':limit,'passed':val>=limit})
 olddiag=[]
 for q in old['sites']:
  i,j=divmod(q['native_cell_id'],3000);rr,cc=divmod(q['coarse_cell_id'],600);assert bool(land[i,j])==q['native_land']
  T=A['land_temperature'][:,rr,cc]-.006*(h[i,j]-hc[rr,cc]);d0=point(A['precip'][:,rr,cc],T,A['wind_e'][:,rr,cc],A['wind_n'][:,rr,cc],q['reference_P_earth_mm'],q['reference_T_C'],q['reference_wind_proxy_e'],q['reference_wind_proxy_n']) if q['usable_land_point'] else None
  olddiag.append({'id':q['id'],'split':q['group'],'usable':q['usable_land_point'],'diagnostic':d0})
 summary={}
 for split in ['diagnostic','holdout']:
  pp=[q['diagnostic'] for q in points if q['split']==split and q['diagnostic'] is not None and q['diagnostic']['P_fraction_MAE'] is not None];gg=[q for q in groups if q['split']==split];ee=[v['climate'] for q in gg for v in q['edge_climate'] if v['climate'] is not None and v['climate']['season_relative_share_MAE'] is not None]
  summary[split]={'points_declared':18,'points_valid':len(pp),'mean_point_P_fraction_MAE':float(np.mean([q['P_fraction_MAE'] for q in pp])) if pp else None,'wettest_matches':sum(q['wettest_match'] for q in pp),'groups_declared':6,'groups_complete_distinct':sum(q['complete_distinct_model'] and q['complete_distinct_source'] for q in gg),'groups_native_role_core_and_resolvable':sum(q['native_core_and_resolvable'] for q in gg),'pairs_valid':len(ee),'mean_pair_relative_share_MAE':float(np.mean([q['season_relative_share_MAE'] for q in ee])) if ee else None}
 stats={'17_pass':sum(q['passed'] for q in broad),'5_pass':sum(q['passed'] for q in cs)}
 if name in baselines:assert stats['17_pass']==baselines[name]['broad_17_plus_5']['site_pass'] and stats['5_pass']==baselines[name]['broad_17_plus_5']['contrast_pass']
 physical=name in ('P','PF')
 norm=None
 if physical:
  factor=365.25/56
  scaled=[]
  for q,b0 in zip(broad,bd['sites']):
   vv=dict(q['values']);vv['p']*=factor;vv['p_min']*=factor
   c0={k:lo<=vv[k]<=hi for k,(lo,hi) in b0['criteria'].items()};scaled.append({'id':q['id'],'values':vv,'checks':c0,'passed':all(c0.values())})
  norm={'factor':factor,'ratio_invariant':True,'17_annualized_trace_only':sum(q['passed'] for q in scaled),'5_annualized_trace_only':stats['5_pass'],'sites':scaled,'scope':'Annualized physical56-day totals by 365.25/56 only illustrative comparison, no W110 gate or physical acceptance; no model-year redesign.'}
  assert norm['17_annualized_trace_only']==r['normalized_diagnostic_not_gate']['old17_pass_diagnostic'] and norm['5_annualized_trace_only']==r['normalized_diagnostic_not_gate']['old5_pass_diagnostic']
 output.append(dict(case=name,climate_sha=sha(f),height_sha=arrsha(h),points=points,groups=groups,summary=summary,broad_17=broad,contrasts_5=cs,broad_summary=stats,unchanged_W113_points=olddiag,absolute_precip_trace_only=physical,physical_annualized_diagnostic=norm,time_basis='56-day actual (4x14d, 56x6h per season)' if physical else 'legacy 128 design step per season, not physical day unit'))
 print(name,stats,summary)
result={'contract_sha':sha(o/'contract.md'),'source_hashes':{str(p):sha(p) for p in [w114,w113,broadp,geop,s/'combined-land-topology.npz',s/'territorial-allocation-W108.npz']},'splits':{'diagnostic':sorted(cal),'holdout':sorted(hold)},'cases':output,'new_acceptance':False,'implementation':False}
(o/'reference-diagnostic.json').write_text(json.dumps(result,indent=2)+'\n')
for fname,rows in [('group-comparison.csv',table),('point-comparison.csv',pointtable)]:
 with (o/fname).open('w',encoding='utf-8-sig',newline='') as f:
  q=csv.DictWriter(f,fieldnames=list(rows[0]));q.writeheader();q.writerows(rows)
