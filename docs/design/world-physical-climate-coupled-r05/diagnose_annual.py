"""Coarse regional annual diagnostic, not a claim of full causal attribution."""
import numpy as np,json
from pathlib import Path
p=Path(__file__).resolve().parent;days=np.array([31,28,31,30,31,30,31,31,30,31,30,31],float)/365
rows=[]
for version,root,label in [('R04',p.parent/'livs-physical-climate-r04','ANNUAL10'),('R05',p,'ANNUAL10'),('R05 no added vertical mixing',p,'ANNUAL_NOMIX10')]:
 f=np.load(root/f'{label}-monthly.npz');v=f['fields'];lat=f['lat'];sea=f['sea'];land=f['land'];keys=list(f['field_names']);avg=np.tensordot(days,v,axes=(0,0))
 for name,selector in [('north cap',lat>=50),('tropics',abs(lat)<=30),('south cap',lat<=-50),('global',np.ones(len(lat),bool))]:
  a=np.broadcast_to(selector[:,None],sea.shape).astype(float);w=a*sea
  def m(x,weight):return float(np.sum(x*weight)/np.sum(weight))
  mt=[m(x,w) for x in v[:,keys.index('sea_C')]]
  rows.append({'version':version,'zone':name,'air_C':m(avg[keys.index('air_C')],a),'sea_annual_C':m(avg[keys.index('sea_C')],w),'sea_month_min_C':min(mt),'sea_month_max_C':max(mt),'SW_abs_Wm2':m(avg[keys.index('SWabs')],a),'OLR_Wm2':m(avg[keys.index('OLR')],a),'net_TOA_Wm2':m(avg[keys.index('SWabs')]-avg[keys.index('OLR')],a),'cloud_proxy':m(avg[keys.index('cloud_proxy')],a),'ice_annual_m':m(avg[keys.index('ice_m')],w)})
(p/'annual-zone-diagnostic.json').write_text(json.dumps({'scope':'10x20 coarse aggregate; polar cap centers >=50 degrees; no causal attribution to atmospheric transport or radiation from these metrics alone','rows':rows},indent=2)+'\n')
for r in rows:print(r)
