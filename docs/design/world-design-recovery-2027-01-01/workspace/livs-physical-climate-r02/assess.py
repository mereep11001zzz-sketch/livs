from pathlib import Path
import numpy as np,csv,json,hashlib
P=Path(__file__).resolve().parent;B=P.parent
geo=B/'livs-minashiro-south-r02/N08-geography-design-r02.npz'
G=np.load(geo);land=G['land'].ravel();elev=G['z'].ravel();owner=G['territory'].ravel();ix=np.flatnonzero(land);days=np.array([31,28,31,30,31,30,31,31,30,31,30,31]);area=4*np.pi*1250**2/land.size
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter='\t'))
def wr(p,rs):
 with p.open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
countries=read(B/'livs-history-society-r05/geo-177-crosswalk.tsv'); C={r['country_id']:int(r['stable_grid_index']) for r in countries};names={r['country_id']:r['LIVS_name'] for r in countries}
assert len(C)==177; ids=owner[ix];count=np.bincount(ids,minlength=400);ks=np.array(list(C.values()));assert all(count[ks]>0)
south=read(B/'livs-minashiro-south-r02/island-drainage-design.tsv'); isles={}
for r in south:isles.setdefault(r['island'],[]).append(int(r['cell']))
target=read(B/'livs-minashiro-south-r02/monthly-climate-design.tsv');tg={(r['island'],int(r['month'])):r for r in target}
def run(label):
 f=np.load(P/f'{label}-monthly.npz');data=f['fields'];H,W=data.shape[2:];q=1500//H;co=(ix//3000//q)*W+(ix%3000//q);l=f['land'].ravel(); h=f['height'].ravel();sea=f['sea'].ravel();crows=[];irows=[]
 for m in range(12):
  def fld(j):return data[m,j].ravel()[co].astype(float)
  # Approximate fine-cell local temperature from the grid mean lower-air actual temperature.
  T=fld(0)+.006*(l[co]*h[co]-elev[ix]);rain=fld(7)/l[co];runoff=fld(8)/l[co];et=fld(9)/l[co];snow=fld(10)/l[co];soil=fld(11)/l[co]
  values=[np.bincount(ids,weights=v,minlength=400) for v in (T,rain,runoff,et,snow,soil)]
  for c,k in C.items():
    t,r,q1,e,s,u=[float(v[k]/count[k]) for v in values]
    crows.append(dict(case=label,country_id=c,name=names[c],month=m+1,area_km2=round(count[k]*area,4),temperature_C=round(t,4),rain_mm=round(r,4),runoff_mm=round(q1,4),ET_mm=round(e,4),snow_mm=round(s,4),soil_mm=round(u,4),physical_regional_climate_qualified=False))
  for n,it in isles.items():
    j=np.searchsorted(ix,it); assert np.all(ix[j]==it)
    # nearest separate sea temperature not guessed (coarse mixed cell may not contain sea)
    v=tg[n,m+1];irows.append(dict(case=label,island=n,month=m+1,air_C=round(float(T[j].mean()),4),rain_mm=round(float(rain[j].mean()),4),runoff_mm=round(float(runoff[j].mean()),4),target_air_C=float(v['air_C']),target_rain_mm=float(v['rain_mm']),qualified=False))
 wr(P/f'{label}-country-month.tsv',crows);wr(P/f'{label}-island-month.tsv',irows)
 annual=[]
 for c in C:
  rr=[x for x in crows if x['country_id']==c];annual.append(dict(case=label,country_id=c,name=names[c],air_C=round(float(np.average([x['temperature_C'] for x in rr],weights=days)),4),rain_mm=round(sum(x['rain_mm'] for x in rr),4),runoff_mm=round(sum(x['runoff_mm'] for x in rr),4),temperature_min_month_C=min(x['temperature_C'] for x in rr),temperature_max_month_C=max(x['temperature_C'] for x in rr),qualified=False))
 wr(P/f'{label}-country-annual.tsv',annual)
 return {'country_month_rows':len(crows),'land_cells':int(land.sum()),'country_cells':int(count[ks].sum()),'island_rows':len(irows),'island_core_min_max_C':[min(x['air_C'] for x in irows if x['island']=='南凪本島'),max(x['air_C'] for x in irows if x['island']=='南凪本島')],'island_core_annual_rain_mm':sum(x['rain_mm'] for x in irows if x['island']=='南凪本島'),'qualified':False}
def diff(a,b):
 a=np.load(a);b=np.load(b);rs={}
 for k in a.files:
  x=a[k].astype(float);y=b[k].astype(float)
  if y.shape[0]==2*x.shape[0]:y=y.reshape(x.shape[0],2,x.shape[1],2).mean((1,3))
  assert y.shape==x.shape
  rs[k]={'rms':float(np.sqrt(np.mean((x-y)**2))),'mean_delta':float(y.mean()-x.mean())}
 return rs
if __name__=='__main__':
 cases=['RADIATIVE75','RADIATIVE_COLD75','RADIATIVE_HALF75','RADIATIVE_FINE150'];out={}
 for c in cases:
  if (P/f'{c}-monthly.npz').exists():out[c]=run(c)
  if (P/f'{c}-audit.json').exists():
    a=json.loads((P/f'{c}-audit.json').read_text());out.setdefault(c,{})['numeric']={'energy':a['max_step_heat_residual_Jm2']<.01,'water':a['max_step_water_residual_mm']<1e-7,'salt':a['max_salt_residual_kg_m2']<1e-8,'brine_domain':a['max_salinity_psu']<=80.001,'pressure_diagnostic':a['max_wind_force_residual_m_s2']<1e-10,'solar':abs(a['annual_sun_Wm2']-1361/4)/(1361/4)<.002}
    out[c]['periodic_TOA_pass']=abs(a['annual'][-1]['net_TOA_Wm2'])<=1
    out[c]['annual_air_rms_pass']=a['annual'][-1]['year_air_RMS_change_C'] is not None and a['annual'][-1]['year_air_RMS_change_C']<=.2
    out[c]['global_climate_qualified']=False
 cmp={}
 for n,a,b in [('half_time_2y','RADIATIVE75-year2','RADIATIVE_HALF75-year2'),('grid_2y','RADIATIVE75-year2','RADIATIVE_FINE150-year2'),('warm_cold_6y','RADIATIVE75-year6','RADIATIVE_COLD75-year6')]:
  if (P/(a+'.npz')).exists() and (P/(b+'.npz')).exists():cmp[n]=diff(P/(a+'.npz'),P/(b+'.npz'))
 (P/'integration-audit.json').write_text(json.dumps({'cases':out,'matched_comparisons':cmp,'physical_climate_qualified':False,'global_current_coupling':False},indent=2));print(json.dumps({'cases':out,'matched_comparisons':cmp},ensure_ascii=False))
