#!/usr/bin/env python3
"""Secondary Dhofar/Hajar altitude and wind diagnostic; never changes acceptance criteria."""
import argparse,json,hashlib,math
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--groups',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--D-height',type=Path,required=True);p.add_argument('--transects',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('cases',nargs='+');a=p.parse_args()
G=json.loads(a.groups.read_text())['groups'];s=a.source;z=np.load(s/'elevation-candidate.npz')['height_m'].copy();v=np.load(s/'island-patch.npz');r0,r1,c0,c1=v['crop'];z[r0:r1,c0:c1]=v['height_m'];v=np.load(s/'terrain-C-patch.npz');z[v['rows'],v['cols']]=v['height_m'];v=np.load(s/'L-from-C-height-patch.npz');z.ravel()[v['cell_id']]=v['height_m']
hD=np.fromfile(a.D_height,dtype='<i2').reshape(1500,3000);land=np.load(s/'combined-land-topology.npz')['landmask']
assert hashlib.sha256(z.tobytes()).hexdigest()=='d17ad8da416c844cd3f0a0d0b5753b05ff54a49016b5e08e31819b451f449749'
assert hashlib.sha256(hD.tobytes()).hexdigest()=='c190ef4dce6cdb4a780e3579ec3ee37e60656226a87c62f5df72ffd5205463ff'
def agg(x):return x.reshape(300,5,600,5).mean((1,3),dtype=np.float64)
LF=agg(land);coarse={'L':agg(np.where(land,z,0))/np.maximum(LF,1e-12),'D':agg(np.where(land,hD,0))/np.maximum(LF,1e-12)}
groupids={k:np.array(G[k]['cell_ids']) for k in ['OMN_south_coast','OMN_south_interior','OMN_south_ridge_search','OMN_hajar','OMN_hajar_interior','ARE_NE','ARE_SW']}
for k in ['OMN_south_coast','OMN_south_interior']:
 q=groupids[k];m=(z.ravel()[q]==hD.ravel()[q])&(z.ravel()[q]<=100);groupids[k+'_unchanged_below100m']=q[m]
 assert m.any()
# Cohorts explicitly fixed using D terrain-only (same IDs for all climate cases), supplementary only.
# Coastal->interior tangent, positive indicates a vector component directed inland on this geographic proxy.
ca=np.array(G['OMN_south_coast']['mean_lon_lat']);ia=np.array(G['OMN_south_interior']['mean_lon_lat']);d=ia-ca;d[0]*=math.cos(math.radians((ca[1]+ia[1])/2));d/=np.linalg.norm(d)
transects=json.loads(a.transects.read_text())['transects'];cases={}
for spec in a.cases:
 name,typ,path=spec.split(':',2);Z=np.load(Path(path)/'climate-candidate.npz');assert np.array_equal(LF,Z['land_fraction']);h=z if typ=='L' else hD;hc=coarse[typ].ravel();fields={k:Z[k].reshape(4,-1) for k in ['land_temperature','precip','wind_e','wind_n']}
 def sample(ids,medium_land=True):
  fine=h.ravel()[ids];ci=(ids//3000//5)*600+ids%3000//5
  tc=fields['land_temperature'][:,ci];P=fields['precip'][:,ci];u=fields['wind_e'][:,ci];v=fields['wind_n'][:,ci];block=hc[ci];offset=-.006*(fine-block)
  if medium_land:assert land.ravel()[ids].all()
  tn=tc+offset
  bare=128*np.clip(.1+.038*np.maximum(tc,0),.08,2.2).sum(0)
  return dict(fine_cells=len(ids),coarse_cells=len(np.unique(ci)),native_mean_m=float(fine.mean()),coarse_mean_land_height_m=float(block.mean()),coarse_T_C=tc.mean(1).tolist() if medium_land else None,native_lapse_T_C=tn.mean(1).tolist() if medium_land else None,native_lapse_adjust_C=float(offset.mean()) if medium_land else None,coarse_annual_P_mm=float(P.sum(0).mean()),P_model_seasons_mm=P.mean(1).tolist(),wind_e_model_component=u.mean(1).tolist(),wind_n_model_component=v.mean(1).tolist(),wind_projection_inland_model_component=(u*d[0]+v*d[1]).mean(1).tolist(),P_over_bare_thermal_proxy=float(P.sum(0).mean()/bare.mean()) if medium_land else None)
 m={k:sample(ids) for k,ids in groupids.items()}
 # same original terrain-review source transects, no selecting points from observed climate.
 tx={}
 for k,v in transects.items():
  pts=[]
  for q in v['samples']:
   i=q['native_cell_id'];l=bool(land.ravel()[i]);t=sample(np.array([i]),l)
   assert t['native_mean_m']==q[typ+'_height_m']
   pts.append({'id':i,'distance_along_km':q['distance_along_km'],'medium':q['medium'],'LIVS_lon_lat_deg':q['LIVS_lon_lat_deg'],'source_earth_lon_lat_deg':q['earth_target_lon_lat_deg'],'metrics':t})
  tx[k]=pts
 cases[name]={'type':typ,'group_metrics':m,'original_transect_samples':tx}
diffs={}
for label,x,y in [('terrain_only','D','L'),('global_two_layer_given_D','G','D'),('upper_wind_given_G','U','G'),('vertical_exchange_given_G','X','G'),('condensation_given_G','C','G')]:
 if x not in cases or y not in cases:continue
 rows={}
 for k in groupids:
  m,n=cases[x]['group_metrics'][k],cases[y]['group_metrics'][k];dh=m['native_mean_m']-n['native_mean_m'];db=m['coarse_mean_land_height_m']-n['coarse_mean_land_height_m']
  dt=np.array(m['coarse_T_C'])-n['coarse_T_C'];dn=np.array(m['native_lapse_T_C'])-n['native_lapse_T_C'];dl=m['native_lapse_adjust_C']-n['native_lapse_adjust_C'];alt=-.006*db;nativealt=-.006*dh;assert np.allclose(dn,dt+dl,atol=1e-10)
  rows[k]={'native_height_delta_m':dh,'coarse_mean_height_delta_m':db,'coarse_T_delta_C':dt.tolist(),'coarse_base_lapse_from_height_C':alt,'coarse_T_delta_minus_base_lapse_C':(dt-alt).tolist(),'additional_native_lapse_delta_C':dl,'native_T_delta_C':dn.tolist(),'native_expected_height_lapse_C':nativealt,'native_T_delta_minus_height_lapse_C':(dn-nativealt).tolist(),'P_delta_model_season_mm':(np.array(m['P_model_seasons_mm'])-n['P_model_seasons_mm']).tolist()}
 diffs[label]=rows
report={'schema':'WORLD113 secondary diagnostics, not acceptance score','unchanged_lowland_subset_fixed_ids':{k:v.tolist() for k,v in groupids.items() if 'unchanged' in k},'inland_tangent_E_N':d.tolist(),'temperature':'Tnative=Tlandcoarse−.006*(nativeHeight−coarseMeanLandHeight); decomposition to W109 known base height lapse; remaining term includes any other thermal changes; rainfall not native downscaled. Wind metric model vector projected toward original interior, not measured real wind or fog moisture flux.','cases':cases,'factorial_temperature_decomposition':diffs,'new_gates':False}
a.out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
for k,c in cases.items():
 print(k,[(h,m['fine_cells'],round(m['P_model_seasons_mm'][1],2),round(m['coarse_T_C'][1],2),round(m['native_lapse_T_C'][1],2),round(m['wind_projection_inland_model_component'][1],2)) for h,m in c['group_metrics'].items() if 'south' in h])

