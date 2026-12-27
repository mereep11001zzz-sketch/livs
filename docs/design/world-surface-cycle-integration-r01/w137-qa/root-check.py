R0=ROOT/'w137-root'
if (R0/'air-land-exchange-results.json').exists():
 rr=read(R0/'air-land-exchange-results.json');ds=rows(R0/'air-land-daily.csv')
 for p,h in rr['sources'].items():ck('root EOS source '+p,sha(ROOT/p)==h)
 cols=['vapor_mm','cloud_liquid_mm','cloud_ice_mm','surface_liquid_mm','surface_snow_mm']
 def rsat(T):
  cp=4186. if T>=273.16 else 2106.;L=2.5008e6 if T>=273.16 else 2834350.;dc=1850.-cp
  return 1000*611.657*math.exp((L-dc*273.16)/461.5*(1/273.16-1/T)+dc/461.5*math.log(T/273.16))/(461.5*T)
 for sc,s in rr['results'].items():
  d=[x for x in ds if x['scenario']==sc];ck('root '+sc+' exact 56day 3boxes',len(d)==168)
  prev={n:None for n in ['Ocean','Coastal land','Highland']}
  for day in range(1,57):
   dr=[x for x in d if int(x['day'])==day]
   mass=sum(float(x[c]) for x in dr for c in cols)
   ck('root '+sc+' '+str(day)+' independent total water',abs(mass-1056)<1e-7,abs(mass-1056))
   ptotal=sum(float(x['cumulative_rain_snow_mm']) for x in dr);etotal=sum(float(x['cumulative_evap_mm']) for x in dr)
   atm=sum(float(x[c]) for x in dr for c in cols[:3]);ck('root '+sc+' '+str(day)+' atmospheric vapor+cloud P-E balance',abs(atm-(21+etotal-ptotal))<1e-7)
   for x in dr:
    t=float(x['temperature_K']);v=float(x['vapor_mm']);l=float(x['cloud_liquid_mm']);i=float(x['cloud_ice_mm']);cap=rsat(t)
    ck('root '+sc+' '+str(day)+' '+x['box']+' EOS phase saturation',v<=cap+1e-8 and min(v,l,i)>=-1e-9 and (l+i<1e-8 or abs(v-cap)<1e-8) and (l<1e-8 or t>=273.16-1e-8) and (i<1e-8 or t<=273.16+1e-8))
    old=prev[x['box']]
    snow=float(x['surface_snow_mm']);s0=5 if x['box']=='Highland' else 0;ck('root '+sc+' '+str(day)+' '+x['box']+' snow storage',abs(snow-(s0+float(x['cumulative_snow_mm'])-float(x['cumulative_melt_mm'])))<1e-8 and snow>=0)
    if old:
     ck('root '+sc+' '+str(day)+' '+x['box']+' cumulative precipitation/evaporation',all(float(x[c])>=float(old[c])-1e-12 for c in ['cumulative_rain_snow_mm','cumulative_evap_mm','cumulative_snow_mm','cumulative_melt_mm']))
    prev[x['box']]=x
   if day==56:
    ck('root '+sc+' final totals independently',all(abs(float(x['cumulative_rain_snow_mm'])-s['precipitation_mm'][k])<1e-8 and abs(float(x['cumulative_evap_mm'])-s['evap_mm'][k])<1e-8 for k,x in enumerate(dr)))
 pending('root energy ledger independent absolute reconstruction','daily CSV gives mass, phase and temperature plus reported residual, no absolute surface energy source/flux per step; physical atmosphere not measured.')

R0=ROOT/'w137-root'
if (R0/'air-land-rate-results.json').exists():
 rr=read(R0/'air-land-rate-results.json');ds=rows(R0/'air-land-rate-daily.csv')
 for p,h in rr['sources'].items():ck('root rate EOS source '+p,sha(ROOT/p)==h)
 cols=['vapor_mm','cloud_liquid_mm','cloud_ice_mm','surface_liquid_mm','surface_snow_mm']
 def rsat(T):
  cp=4186. if T>=273.16 else 2106.;L=2.5008e6 if T>=273.16 else 2834350.;dc=1850.-cp
  return 1000*611.657*math.exp((L-dc*273.16)/461.5*(1/273.16-1/T)+dc/461.5*math.log(T/273.16))/(461.5*T)
 for sc,s in rr['results'].items():
  d=[x for x in ds if x['scenario']==sc];ck('root rate '+sc+' exact 56day 3boxes',len(d)==168)
  prev={n:None for n in ['Ocean','Coastal land','Highland']}
  for day in range(1,57):
   dr=[x for x in d if int(x['day'])==day]
   mass=sum(float(x[c]) for x in dr for c in cols)
   ck('root rate '+sc+' '+str(day)+' independent total water',abs(mass-1056)<1e-7,abs(mass-1056))
   ptotal=sum(float(x['cumulative_rain_snow_mm']) for x in dr);etotal=sum(float(x['cumulative_evap_mm']) for x in dr)
   atm=sum(float(x[c]) for x in dr for c in cols[:3]);ck('root rate '+sc+' '+str(day)+' atmospheric vapor+cloud P-E balance',abs(atm-(21+etotal-ptotal))<1e-7)
   for x in dr:
    t=float(x['temperature_K']);v=float(x['vapor_mm']);l=float(x['cloud_liquid_mm']);i=float(x['cloud_ice_mm']);cap=rsat(t)
    ck('root rate '+sc+' '+str(day)+' '+x['box']+' EOS phase saturation',v<=cap+1e-8 and min(v,l,i)>=-1e-9 and (l+i<1e-8 or abs(v-cap)<1e-8) and (l<1e-8 or t>=273.16-1e-8) and (i<1e-8 or t<=273.16+1e-8))
    old=prev[x['box']]
    snow=float(x['surface_snow_mm']);s0=5 if x['box']=='Highland' else 0;ck('root rate '+sc+' '+str(day)+' '+x['box']+' snow storage',abs(snow-(s0+float(x['cumulative_snow_mm'])-float(x['cumulative_melt_mm'])))<1e-8 and snow>=0)
    if old:
     ck('root rate '+sc+' '+str(day)+' '+x['box']+' cumulative precipitation/evaporation',all(float(x[c])>=float(old[c])-1e-12 for c in ['cumulative_rain_snow_mm','cumulative_evap_mm','cumulative_snow_mm','cumulative_melt_mm']))
    prev[x['box']]=x
   if day==56:
    ck('root rate '+sc+' final totals independently',all(abs(float(x['cumulative_rain_snow_mm'])-s['precipitation_mm'][k])<1e-8 and abs(float(x['cumulative_evap_mm'])-s['evap_mm'][k])<1e-8 for k,x in enumerate(dr)))
 pending('root rate energy ledger independent absolute reconstruction','daily CSV gives mass, phase and temperature plus reported residual, no absolute surface energy source/flux per step; physical atmosphere not measured.')
