#!/usr/bin/env python3
"""Exact standard-pressure levels from NOAA IGRA2.2 sounding files. No interpolation.
Nominal 00/12Z independently; one record per launch per level; monthly min10
observations, climatological monthly mean equal year weights, seasonal day weights.
Coverage flag >=15 of 20 years in each of the three calendar months (not WMO official normals).
"""
import csv,gzip,hashlib,math,json,pathlib,sys,zipfile,calendar
from collections import defaultdict,Counter
import numpy as np
P=pathlib.Path(__file__).resolve().parent
RAW=pathlib.Path(sys.argv[1])
IDS=["MUM00041256","MUM00041316","KUM00040582","QAM00041169","AEM00041217","BGM00041923","GRM00016716","JAM00047646"]
LEVELS=(925,850,700,500)
VARS={"U_ms":"m/s","V_ms":"m/s","wind_speed_ms":"m/s","T_C":"degC","RH_pct":"%","DPDP_C":"degC","vapour_Pa":"Pa","q_gkg":"g/kg","GPH_m":"m"}
SEASON={"DJF":[12,1,2],"MAM":[3,4,5],"JJA":[6,7,8],"SON":[9,10,11]}
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def write(path,rows):
 if not rows:return
 with open(path,"w",newline="") as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def f(raw):
 return None if raw in (-8888,-9999) else raw/10.
def sat(t):return 611.2*math.exp(17.67*t/(t+243.5))
def fields(line):
 assert len(line)>=51
 p=int(line[9:15]);g=int(line[16:21]);t=f(int(line[22:27]));rh=f(int(line[28:33]));dp=f(int(line[34:39]));d=int(line[40:45]);sp=f(int(line[46:51]))
 if t is not None and not -110<=t<=60:t=None
 if rh is not None and not 0<=rh<=100:rh=None
 if dp is not None and not 0<=dp<=100:dp=None
 if sp is not None and not 0<=sp<=160:sp=None
 if sp is None or not 0<=d<=360: u=v=None
 else:u=-sp*math.sin(math.radians(d));v=-sp*math.cos(math.radians(d))
 # Dewpoint-derived vapour (water saturation Magnus approximation), RH fallback. Not NOAA's vapr monthly product.
 e=sat(t-dp) if t is not None and dp is not None else (sat(t)*rh/100 if t is not None and rh is not None else None)
 q=1000*.622*e/(p-.378*e) if e is not None and 0<=e<p else None
 return {"U_ms":u,"V_ms":v,"wind_speed_ms":sp,"T_C":t,"RH_pct":rh,"DPDP_C":dp,"vapour_Pa":e,"q_gkg":q,"GPH_m":None if g in (-8888,-9999) else g}
def main():
 group=defaultdict(list);prov={};allstations={}
 lines=(P/"igra2-station-list.txt").read_text(errors="replace").splitlines()
 for line in lines:
  i=line[:11]
  if i in IDS:allstations[i]=line
 assert len(allstations)==len(IDS)
 (P/"selected-station-records.txt").write_text("\n".join(allstations[i] for i in IDS)+"\n")
 for i in IDS:
  p=RAW/(i+".zip")
  if not p.exists():continue
  try:
   with zipfile.ZipFile(p) as z:
    assert z.testzip() is None
    assert z.namelist()==[i+"-data.txt"]
    extracted=[];seen=set();launches=0;duplicates=0;selected=0;selected_year=Counter()
    with z.open(z.namelist()[0]) as f:
     while True:
      bh=f.readline()
      if not bh:break
      h=bh.decode("ascii").rstrip("\r\n")
      assert h[0]=="#" and h[1:12]==i
      yr=int(h[13:17]);mo=int(h[18:20]);day=int(h[21:23]);hr=int(h[24:26]);n=int(h[32:36])
      assert n>=0
      keep=2001<=yr<=2020 and hr in (0,12)
      if keep:launches+=1
      used=set();rh=[]
      for _ in range(n):
       b=f.readline();assert b and not b.startswith(b"#")
       if not keep:continue
       l=b.decode("ascii").rstrip("\r\n")
       if l[0]!="1":continue
       p_hpa=int(l[9:15])//100
       if p_hpa not in LEVELS or int(l[9:15])!=p_hpa*100:continue
       k=(yr,mo,day,hr,p_hpa)
       if k in seen:duplicates+=1;continue
       seen.add(k);used.add(p_hpa);rh.append(l);selected+=1;selected_year[yr]+=1
       vals=fields(l)
       for v,q in vals.items():
        if q is not None and math.isfinite(q):group[(i,yr,mo,hr,p_hpa,v)].append(q)
      if rh:extracted.append(h+"\n"+"\n".join(rh)+"\n")
    rawbytes="".join(extracted).encode("ascii")
    ex=P/(i+"-selected-raw.txt.gz")
    ex.write_bytes(gzip.compress(rawbytes,mtime=0))
    prov[i]={"archive_url":f"https://www.ncei.noaa.gov/pub/data/igra/data/data-por/{i}-data.txt.zip","source_archive_bytes":p.stat().st_size,"source_archive_sha256":sha(p),"zip_crc_passed":True,"selected_raw_sha256":hashlib.sha256(rawbytes).hexdigest(),"selected_gzip_sha256":sha(ex),"nominal_00_12_launches":launches,"selected_pressure_records":selected,"duplicate_day_hour_level_skipped":duplicates,"years_selected":dict(selected_year)}
  except (zipfile.BadZipFile,EOFError) as e:print(f"Skip incomplete {i}: {e}",file=sys.stderr);continue
 months=[];monthly=defaultdict(list);yearrows=[]
 for (i,yr,mo,hr,p,v),vals in sorted(group.items()):
  ok=len(vals)>=10
  yearrows.append(dict(station_id=i,year=yr,calendar_month=mo,utc_hour=hr,pressure_hPa=p,variable=v,unit=VARS[v],sample_count=len(vals),mean=float(np.mean(vals)),accepted_month=ok))
  if ok:monthly[(i,mo,hr,p,v)].append((yr,len(vals),float(np.mean(vals))))
 for i in prov:
  for hr in (0,12):
   for p in LEVELS:
    for v in VARS:
     for mo in range(1,13):
      vv=monthly.get((i,mo,hr,p,v),[])
      years=len(vv)
      months.append(dict(station_id=i,calendar_month=mo,utc_hour=hr,pressure_hPa=p,variable=v,unit=VARS[v],valid_year_count=years,sample_count=sum(x[1] for x in vv),first_year=min((x[0] for x in vv),default=None),last_year=max((x[0] for x in vv),default=None),mean=float(np.mean([x[2] for x in vv])) if vv else None,coverage_15_of_20=years>=15))
 index={(r["station_id"],r["calendar_month"],r["utc_hour"],r["pressure_hPa"],r["variable"]):r for r in months}
 seasons=[]
 for i in prov:
  for hr in (0,12):
   for p in LEVELS:
    for v in VARS:
     for name,ms in SEASON.items():
      rr=[index[(i,mo,hr,p,v)] for mo in ms]
      valid=all(x["mean"] is not None for x in rr)
      weights=[float(np.mean([calendar.monthrange(yr,mo)[1] for yr in range(2001,2021)])) for mo in ms]
      seasons.append(dict(station_id=i,season=name,utc_hour=hr,pressure_hPa=p,variable=v,unit=VARS[v],min_valid_year_count=min(x["valid_year_count"] for x in rr),sample_count=sum(x["sample_count"] for x in rr),mean=float(np.average([x["mean"] for x in rr],weights=weights)) if valid else None,coverage_15_of_20_all_3_months=all(x["coverage_15_of_20"] for x in rr)))
 write(P/"year-month-values.csv",yearrows);write(P/"monthly-climatology.csv",months);write(P/"seasonal-climatology.csv",seasons)
 (P/"data-provenance.json").write_text(json.dumps({"period":"2001–2020","station_list_sha256":sha(P/"igra2-station-list.txt"),"data_sources":prov,"station_list_selected_count":len(IDS),"available_stations":len(prov),"year_month_rows":len(yearrows),"monthly_rows":len(months),"seasonal_rows":len(seasons),"monthly_coverage_pass":sum(r["coverage_15_of_20"] for r in months),"seasonal_coverage_pass":sum(r["coverage_15_of_20_all_3_months"] for r in seasons),"nominal_hours":"strict 00/12 separately, no hourly merging","exact_pressure_levels_hPa":LEVELS,"humidity_note":"RH/DPDP are actual reported values; vapour/q estimated using Magnus dewpoint relation, not NOAA derived product; source flags retained in selected lines."},indent=2))
 print("stations",list(prov),"seasonal_rows",len(seasons),"coverage pass",sum(r["coverage_15_of_20_all_3_months"] for r in seasons))
if __name__=="__main__": main()
