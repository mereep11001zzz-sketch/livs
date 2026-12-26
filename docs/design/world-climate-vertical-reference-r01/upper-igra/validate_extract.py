"""Independent read-back of selected compressed exact records and CSV aggregation checks."""
import csv,gzip,hashlib,json,math,pathlib,calendar
from collections import defaultdict
import numpy as np
P=pathlib.Path(__file__).resolve().parent
d=json.loads((P/"data-provenance.json").read_text()); tests={}
m={}
year_path=P/'year-month-values.csv'
year_gz=P/'year-month-values.csv.gz'
year_bytes=year_path.read_bytes() if year_path.exists() else gzip.decompress(year_gz.read_bytes())
for row in csv.DictReader(year_bytes.decode().splitlines()):
 k=(row['station_id'],int(row['year']),int(row['calendar_month']),int(row['utc_hour']),int(row['pressure_hPa']),row['variable'])
 assert k not in m
 m[k]=row
for station,prov in d['data_sources'].items():
 f=P/(station+"-selected-raw.txt.gz"); raw=gzip.decompress(f.read_bytes())
 assert hashlib.sha256(raw).hexdigest()==prov["selected_raw_sha256"]
 assert hashlib.sha256(f.read_bytes()).hexdigest()==prov["selected_gzip_sha256"]
 seen=set(); n=0; winds=defaultdict(list); temps=defaultdict(list)
 for l in raw.decode().splitlines():
  if l.startswith("#"):
   assert l[1:12]==station
   yr=int(l[13:17]); mo=int(l[18:20]); date=int(l[21:23]); hr=int(l[24:26]);assert 2001<=yr<=2020 and hr in (0,12)
  else:
   assert l[0]=="1";p=int(l[9:15])//100;assert p in (925,850,700,500)
   key=(yr,mo,date,hr,p)
   assert key not in seen
   seen.add(key);n+=1
   direction=int(l[40:45]); speed=int(l[46:51])*.1; temp=int(l[22:27])*.1
   k=(station,yr,mo,hr,p)
   if 0<=direction<=360 and 0<=speed<=160:winds[k].append(complex(-speed*math.sin(math.radians(direction)),-speed*math.cos(math.radians(direction))))
   if -110<=temp<=60:temps[k].append(temp)
 assert n==prov["selected_pressure_records"]
 for k,a in winds.items():
  q=sum(a)/len(a)
  for v,c in [('U_ms',q.real),('V_ms',q.imag)]:
   row=m[k+(v,)];assert int(row['sample_count'])==len(a)
   assert math.isclose(float(row['mean']),c,abs_tol=1e-10)
 for k,a in temps.items():
  row=m[k+('T_C',)];assert int(row['sample_count'])==len(a)
  assert math.isclose(float(row['mean']),sum(a)/len(a),abs_tol=1e-10)
 tests[station]={"readback_raw_records":n,"recomputed_wind_year_month_groups":len(winds),"recomputed_temperature_year_month_groups":len(temps),"sha_ok":True}
# verify every monthly and seasonal CSV value/count independent of original aggregator
monthly=defaultdict(list)
for k,row in m.items():
 if row['accepted_month']=='True':
  st,yr,mo,hr,p,v=k;monthly[(st,mo,hr,p,v)].append((float(row['mean']),int(row['sample_count'])))
mn={}
for row in csv.DictReader(open(P/'monthly-climatology.csv')):
 k=(row['station_id'],int(row['calendar_month']),int(row['utc_hour']),int(row['pressure_hPa']),row['variable']);a=monthly.get(k,[])
 assert int(row['valid_year_count'])==len(a)
 assert int(row['sample_count'])==sum(n for _,n in a)
 assert (row['coverage_15_of_20']=='True')==(len(a)>=15)
 if a:assert math.isclose(float(row['mean']),sum(v for v,n in a)/len(a),abs_tol=1e-10)
 else:assert row['mean']==''
 mn[k]=row
seasons={"DJF":[12,1,2],"MAM":[3,4,5],"JJA":[6,7,8],"SON":[9,10,11]};ns=0
for row in csv.DictReader(open(P/'seasonal-climatology.csv')):
 k=(row['station_id'],int(row['utc_hour']),int(row['pressure_hPa']),row['variable']);ms=seasons[row['season']]
 a=[mn[(k[0],mo,*k[1:])] for mo in ms]
 assert int(row['min_valid_year_count'])==min(int(x['valid_year_count']) for x in a)
 assert int(row['sample_count'])==sum(int(x['sample_count']) for x in a)
 if all(x['mean'] for x in a):
  w=[sum(calendar.monthrange(y,mo)[1] for y in range(2001,2021))/20 for mo in ms]
  assert math.isclose(float(row['mean']),sum(float(x['mean'])*z for x,z in zip(a,w))/sum(w),abs_tol=1e-10)
 else:assert row['mean']==''
 ns+=1
out={'status':'PASS','per_station':tests,'verified_all_monthly_rows':len(mn),'verified_all_seasonal_rows':ns,'verified_year_month_wind_and_temperature':'independent summation and counts from exact selected raw data; RH and humidity derivation not independently validated against official vapour product','csv_sha256':{name:hashlib.sha256(year_bytes if name=='year-month-values.csv' else (P/name).read_bytes()).hexdigest() for name in ['year-month-values.csv','monthly-climatology.csv','seasonal-climatology.csv']}}
if year_gz.exists():
 assert gzip.decompress(year_gz.read_bytes())==year_bytes
 out['year_month_storage']={'uncompressed_sha256':hashlib.sha256(year_bytes).hexdigest(),'compressed_sha256':hashlib.sha256(year_gz.read_bytes()).hexdigest(),'uncompressed_bytes':len(year_bytes),'compressed_bytes':year_gz.stat().st_size,'lossless_roundtrip':True}
(P/'validation.json').write_text(json.dumps(out,indent=2));print(out)
