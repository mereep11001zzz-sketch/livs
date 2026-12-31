"""Coarse regional annual diagnostic, not a claim of full causal attribution."""
import numpy as np,json
from pathlib import Path
p=Path(__file__).resolve().parent;days=np.array([31,28,31,30,31,30,31,31,30,31,30,31],float)/365
rows=[]
for version,root,label in [('R05',p.parent/'livs-physical-climate-r05','ANNUAL10'),('R06 band',p,'ANNUAL10'),('R06 grey',p,'ANNUAL_GREY10'),('R06 smallK',p,'ANNUAL_SMALLK10')]:
 if not (root/f'{label}-monthly.npz').exists():continue
 f=np.load(root/f'{label}-monthly.npz');v=f['fields'];lat=f['lat'];sea=f['sea'];land=f['land'];keys=list(f['field_names']);avg=np.tensordot(days,v,axes=(0,0))
 for name,selector in [('north cap',lat>=50),('tropics',abs(lat)<=30),('south cap',lat<=-50),('global',np.ones(len(lat),bool))]:
  a=np.broadcast_to(selector[:,None],sea.shape).astype(float);w=a*sea
  def m(x,weight):return float(np.sum(x*weight)/np.sum(weight))
  mt=[m(x,w) for x in v[:,keys.index('sea_C')]]
  rows.append({'version':version,'zone':name,'air_C':m(avg[keys.index('air_C')],a),'sea_annual_C':m(avg[keys.index('sea_C')],w),'sea_month_min_C':min(mt),'sea_month_max_C':max(mt),'SW_abs_Wm2':m(avg[keys.index('SWabs')],a),'OLR_Wm2':m(avg[keys.index('OLR')],a),'net_TOA_Wm2':m(avg[keys.index('SWabs')]-avg[keys.index('OLR')],a),'cloud_proxy':m(avg[keys.index('cloud_proxy')],a),'ice_annual_m':m(avg[keys.index('ice_m')],w),'mid_air_C':m(avg[keys.index('air_upper_C')],a),'top_air_C':m(avg[keys.index('air_top_C')],a) if 'air_top_C' in keys else None,'column_vapor_kgm2':sum(m(avg[keys.index(k)],a) for k in ['vapor_low_kgm2','vapor_mid_kgm2','vapor_top_kgm2']) if 'air_top_C' in keys else None})
(p/'annual-zone-diagnostic.json').write_text(json.dumps({'scope':'10x20 coarse aggregate; polar cap centers >=50 degrees; no causal attribution to atmospheric transport or radiation from these metrics alone','rows':rows},indent=2)+'\n')
for r in rows:print(r)
# Surface land skin temperature at named island raster cells, independent of lower-layer representative T.
import csv
geo=np.load(Pgeo:=p.parent/'livs-minashiro-south-r02/N08-geography-design-r02.npz')
with (p.parent/'livs-minashiro-south-r02/island-drainage-design.tsv').open(encoding='utf-8-sig') as f:
 cells=[int(r['cell']) for r in csv.DictReader(f,delimiter='\t') if r['island']=='南凪本島']
ix=np.array(cells);skins=[]
for label in ['ANNUAL10','ANNUAL_GREY10','ANNUAL_SMALLK10']:
 ff=p/f'{label}-monthly.npz'
 if not ff.exists():continue
 f=np.load(ff);H,W=f['land'].shape;n=1500//H;co=(ix//3000//n)*W+(ix%3000//n)
 z=f['height'].ravel()[co];T=f['fields'][:,2].reshape(12,-1)[:,co]+.006*(z-geo['z'].ravel()[ix])
 skins.append({'case':label,'month_land_skin_C':T.mean(axis=1).tolist(),'minimum_skin_C':float(T.mean(axis=1).min()),'maximum_skin_C':float(T.mean(axis=1).max()),'not_surface_air_temperature':True})
(p/'south-nagi-land-skin-screen.json').write_text(json.dumps(skins,ensure_ascii=False,indent=2)+'\n')
