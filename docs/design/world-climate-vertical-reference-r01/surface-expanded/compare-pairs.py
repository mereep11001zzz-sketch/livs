#!/usr/bin/env python3
"""W114 predeclared contrast diagnostics. Derived metadata only; frozen site bytes untouched."""
import argparse,collections,hashlib,math,json,csv
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--prior',type=Path,required=True);p.add_argument('--data',type=Path,default=Path(__file__).parent);a=p.parse_args();d=a.data
read=lambda p:json.loads(p.read_text())
def write(p,v):p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
def sha(b):return hashlib.sha256(b).hexdigest()
s=read(d/'sites.json');frozen=read(d/'predeclaration.json');assert sha((d/'sites.json').read_bytes())==frozen['sites_sha256']
old=read(a.prior/'seasonal-reference.json');new=read(d/'seasonal-reference.json')
assert len(s)==len(new)==36 and len(old)==23
assert not {tuple(r['earth_lon_lat']) for r in old}&{tuple(r['earth_lon_lat']) for r in new}
groups={
 'DHOFAR':('Asia','C1 western/southern Asia (OMN geographic motif)','Dhofar coastal fog/rain, upland enhancement vs drier inland; compare JJA rain and RH'),
 'HAJAR':('Asia','C1 western Asia (OMN geographic motif)','Coast vs mountain grid elevation and temperature vs inland basin; compare rainfall distribution without forcing sign'),
 'UAE':('Asia','C1 western Asia (ARE geographic motif)','Hot sandy interior vs cooler upland and humid coast; rainfall seasonality and humidity'),
 'MED':('Asia','C2-S Mediterranean coastal geographic motif','Winter precipitation fraction and summer drought coast vs mountain vs interior'),
 'LEVANT':('Asia','PSX Mediterranean / western Asia geographic motif','Winter precipitation fraction, coastal/highland/lee valley contrast'),
 'MONSOON-BAY':('Asia','C1-S','JJA monsoon concentration; lowland/hill uplift and inland plain rainfall'),
 'MONSOON-GHATS':('Asia','C1-S','JJA monsoon concentration and coast/upland/lee differences'),
 'CASCADES':('North America','C4-W','Pacific coast to mountain/lee interior; winter rain and rain shadow'),
 'ANDES':('South America','C5-S motif only, not its anchor correction','Coastal winter rain, Andean altitude and eastern rain shadow'),
 'AUSTRALIA':('Oceania','C6 source; mapping must invert continuous R03 and apply R04 -475,+32 pixel translation for actual C6 group','Tropical coast/tableland/inland summer wet season and interior aridity'),
 'NAMIB':('Africa','C3-S','Coastal desert humidity vs inland precipitation, central highland temperature'),
 'JAPAN':('Asia','C1-I','Pacific/Sea of Japan winter wind and precipitation, mountain temperature contrast')}
for r in new:
 ec,cm,h=groups[r['group']];r['earth_continent']=ec;r['LIVS_continent_motif_hint']=cm;r['expected_contrast_design_question']=h
 if r['group']=='AUSTRALIA':r['R04_C6_translation_for_later_mapping']={'dx':-475,'dy':32,'coordinate_status':'Earth remains fixed; no LIVS mapping performed'}
allrows=old+new
signatures=collections.defaultdict(list);params={}
for r in allrows:
 if r['status']!='received':continue
 rp=(a.prior if r in old else d)/r['raw_path'];b=rp.read_bytes();assert sha(b)==r['raw_sha256']
 x=json.loads(b);v=x['properties']['parameter']
 h=sha(json.dumps(v,sort_keys=True,separators=(',',':')).encode());signatures[h].append(r['id']);params[r['id']]=h
duplicates=[{'point_ids':ids,'all_monthly_and_annual_values_exact_same':True,'series_sha256':h,'meaning':'possible same native grid source or coincident series, do not count as independent contrast'} for h,ids in signatures.items() if len(ids)>1 and any(x in {v['id'] for v in new} for x in ids)]
for r in new:
 h=params.get(r['id']);r['monthly_series_signature']=h
 r['same_series_points']=[x for x in signatures[h] if x!=r['id']] if h else []
 if r['same_series_points']:r['quality_flags'].append('exact same complete climatological series as: '+', '.join(r['same_series_points'])+'; not independent native evidence')
 # Atmospheric grid nominal; actual grid cell index not exposed by API, so no fabricated grid identity.
by={v['id']:v for v in allrows};out=[]
def met(r):
 if r['status']!='received':return {'status':'unavailable','annual_P_mm':None}
 P=r['annual']['precip_total_mm'];seas={k:v['precip_total_mm'] for k,v in r['seasonal'].items()}
 return {'status':'received','annual_P_mm':P,'T2M_C':r['annual']['T2M'],'RH2M_pct':r['annual']['RH2M'],'WS10M_m_s':r['annual']['WS10M'],'source_grid_height_m':r['source_elevation_m_reported'],'seasonal_P_mm':seas,'seasonal_fraction':{k:v/P if P>0 else None for k,v in seas.items()},'JJA_DJF_ratio':seas['JJA']/seas['DJF'] if seas['DJF']>0 else None,'peak_season':max(seas,key=seas.get),'source_land_flag':r['coastline_QA']['R03_source_land_at_nearest_grid_point'],'shoreline_caution':r['coastline_QA']['shoreline_caution']}
for g,(ec,cm,h) in groups.items():
 z=[r for r in new if r['group']==g];assert len(z)==3
 anchor=by[z[0]['compare_to_W113_existing']]
 prior_m=met(anchor);vals=[dict(id=x['id'],label=x['label'],role=x['role'],**met(x)) for x in z]
 c=next(x for x in vals if x['role']=='coastal');hi=next(x for x in vals if x['role']=='highland');i=next(x for x in vals if x['role'] not in ['coastal','highland'])
 ok=all(v['status']=='received' for v in vals)
 rec={'group':g,'earth_continent':ec,'LIVS_continent_motif_hint':cm,'expected_contrast_design_question':h,'W113_prior_reference_id':anchor['id'],'prior_reference':prior_m,'sites':vals,'source_pair_status':'all numerical inputs received; compare only, no gate' if ok else 'missing input: preserve null','same_series_groups':[x for x in duplicates if any(v['id'] in x['point_ids'] for v in vals)]}
 if ok:
  rec['highland_minus_coastal']={'height_m':hi['source_grid_height_m']-c['source_grid_height_m'],'T2M_C':hi['T2M_C']-c['T2M_C'],'annual_P_mm':hi['annual_P_mm']-c['annual_P_mm'],'JJA_P_mm':hi['seasonal_P_mm']['JJA']-c['seasonal_P_mm']['JJA'],'DJF_P_mm':hi['seasonal_P_mm']['DJF']-c['seasonal_P_mm']['DJF']}
  rec['third_minus_coastal']={'role':i['role'],'height_m':i['source_grid_height_m']-c['source_grid_height_m'],'T2M_C':i['T2M_C']-c['T2M_C'],'annual_P_mm':i['annual_P_mm']-c['annual_P_mm'],'JJA_P_mm':i['seasonal_P_mm']['JJA']-c['seasonal_P_mm']['JJA'],'DJF_P_mm':i['seasonal_P_mm']['DJF']-c['seasonal_P_mm']['DJF']}
  rec['highland_role_confirmed_in_grid_elevation']=hi['source_grid_height_m']>max(c['source_grid_height_m'],i['source_grid_height_m'])
  if not rec['highland_role_confirmed_in_grid_elevation']:by[hi['id']]['quality_flags'].append('predeclared highland role not higher than both comparison points in reported NASA grid elevation, do not treat as resolved altitude gradient')
  rec['all_three_source_land']=all(v['source_land_flag'] for v in vals)
  rec['independent_complete_series_within_group']=len({params[v['id']] for v in vals})==3
 out.append(rec)
write(d/'seasonal-reference.json',new)
write(d/'paired-comparison.json',out)
q=read(d/'quality-review.json');q.update({'comparison_groups':len(out),'new_site_exact_duplicates_W113':0,'identical_complete_series_groups_involving_new':duplicates,'groups_with_three_different_source_series':sum(x.get('independent_complete_series_within_group',False) for x in out),'groups_grid_highland_role_resolved':sum(x.get('highland_role_confirmed_in_grid_elevation',False) for x in out),'expanded_nonland_sites':[x['id'] for x in new if not x['coastline_QA']['R03_source_land_at_nearest_grid_point']],'expanded_coast_caution_sites':[x['id'] for x in new if x['coastline_QA']['shoreline_caution']],'source_resolution_warning':'MERRA2 POWER meteorology standard 0.5 x 0.625 degree, regional grid values, elevation is grid average; exact same series flags not inferred cell index. https://power.larc.nasa.gov/docs/services/ and https://power.larc.nasa.gov/docs/faqs/data/'})
write(d/'quality-review.json',q)
rws=[]
for g in out:
 for v in g['sites']:
  rws.append({'group':g['group'],'earth_continent':g['earth_continent'],'site':v['id'],'label':v['label'],'role':v['role'],'annual_P_mm':v.get('annual_P_mm'),'T2M_C':v.get('T2M_C'),'RH2M_pct':v.get('RH2M_pct'),'WS10M_m_s':v.get('WS10M_m_s'),'grid_elevation_m':v.get('source_grid_height_m'),'MAM_mm':v.get('seasonal_P_mm',{}).get('MAM'),'JJA_mm':v.get('seasonal_P_mm',{}).get('JJA'),'SON_mm':v.get('seasonal_P_mm',{}).get('SON'),'DJF_mm':v.get('seasonal_P_mm',{}).get('DJF'),'JJA_DJF_ratio':v.get('JJA_DJF_ratio'),'land':v.get('source_land_flag'),'coast_caution':v.get('shoreline_caution'),'same_series_points':';'.join(by[v['id']]['same_series_points'])})
with (d/'paired-comparison.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rws[0]));w.writeheader();w.writerows(rws)
print('groups',len(out),'grid independent',q['groups_with_three_different_source_series'],'highland role resolved',q['groups_grid_highland_role_resolved'],'duplicate',duplicates,'nonland',q['expanded_nonland_sites'])
# W113 seasonal CSV original columns preserved, W114 paired metadata appended.
f=d/'seasonal-reference.csv'
with f.open(encoding='utf-8-sig') as fh: rws2=list(csv.DictReader(fh))
for v in rws2:
 r=by[v['id']]
 for k in ['group','role','label','earth_continent','LIVS_continent_motif_hint','relation','compare_to_W113_existing','expected_contrast_design_question']:
  v[k]=r[k]
 v['same_series_points']=';'.join(r['same_series_points'])
 v['quality_flags']='; '.join(r['quality_flags'])
with f.open('w',encoding='utf-8-sig',newline='') as fh:
 writer=csv.DictWriter(fh,fieldnames=list(rws2[0]));writer.writeheader();writer.writerows(rws2)
