"""Run only when NOAA PSL public endpoint accessible and netCDF4 installed.
No fabricated data: fail closed on downloads, metadata, dimensions or incomplete samples.
Retain monthly nearest-grid values with coverage and surface-pressure flags.
"""
import csv, hashlib, json, pathlib, subprocess, sys, calendar
import numpy as np
P=pathlib.Path(__file__).resolve().parent
BASE="https://psl.noaa.gov/thredds/fileServer/Datasets/ncep.reanalysis.derived"
URL={v:f"{BASE}/pressure/{v}.mon.ltm.1991-2020.nc" for v in ("uwnd","vwnd","air","shum")}
URL["pres"]="https://psl.noaa.gov/thredds/fileServer/Datasets/ncep.reanalysis/Monthlies/surface/pres.mon.ltm.1991-2020.nc"
LEVELS=[925.,850.,700.,500.]
DAYS=np.array([np.mean([calendar.monthrange(y,m)[1] for y in range(1991,2021)]) for m in range(1,13)])
SEASONS={"DJF":[11,0,1],"MAM":[2,3,4],"JJA":[5,6,7],"SON":[8,9,10]}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def num(x):
    return None if not np.isfinite(x) else float(x)
def writecsv(path,rows):
    with path.open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def read_archives(raw):
    from netCDF4 import Dataset, num2date
    sites=json.loads((P/"sites.json").read_text())
    out=[]; sources={}
    for v,url in URL.items():
        f=raw/(v+".nc")
        if not f.exists():
            tmp=f.with_suffix(".partial")
            subprocess.run(["curl","-fLsS","--connect-timeout","20","--max-time","180","-o",str(tmp),url],check=True)
            tmp.replace(f)
        with Dataset(f) as ds:
            lat=np.array(ds["lat"][:]);lon=np.array(ds["lon"][:]);t=ds["time"];var=ds[v];period=t.getncattr("climo_period")
            dates=num2date(t[:],t.units,getattr(t,"calendar","standard"),only_use_cftime_datetimes=True)
            assert len(dates)==12 and [x.month for x in dates]==list(range(1,13))
            assert "1991/01/01" in period and "2020/12/31" in period
            assert np.array_equal(lat,np.arange(90.,-90.1,-2.5)) and np.array_equal(lon,np.arange(0.,360.,2.5))
            assert tuple(var.dimensions)==(("time","lat","lon") if v=="pres" else ("time","level","lat","lon"))
            units=var.units
            expected={"uwnd":["m/s"],"vwnd":["m/s"],"air":["degC","K","degK"],"shum":["grams/kg","g/kg"],"pres":["millibars","hPa"]}[v]
            assert units in expected,(v,units)
            lev=[None] if v=="pres" else list(np.array(ds["level"][:]))
            count=ds["valid_yr_count"]
            sources[v]={"url":url,"sha256":sha(f),"size":f.stat().st_size,"units":units,"period":period,"levels_hPa":[float(x) for x in lev if x is not None],"title":ds.title}
            for s in sites:
                x,y=s["earth_lon_lat"];j=int(np.argmin(abs(lat-y)));i=int(np.argmin(abs((lon-x+180)%360-180)))
                for p in ([None] if v=="pres" else LEVELS):
                    if p not in lev: continue
                    ix=(slice(None),j,i) if p is None else (slice(None),lev.index(p),j,i)
                    a=np.ma.filled(np.ma.asarray(var[ix],dtype=float),np.nan)
                    n=np.ma.filled(np.ma.asarray(count[ix],dtype=float),np.nan)
                    # preserve source values and coverage (including missing)
                    for m,(value,validn) in enumerate(zip(a,n),1):
                        out.append(dict(id=s["id"],earth_lon=x,earth_lat=y,grid_lon=float(lon[i]),grid_lat=float(lat[j]),month=m,variable=v,level_hPa=p,units=units,value=num(value),valid_year_count=num(validn)))
    key={(r["id"],r["month"]):r for r in out if r["variable"]=="pres"}
    for r in out:
        surf=key.get((r["id"],r["month"]))
        p=r["level_hPa"]
        # mean pressure can flag clearly subterranean levels, cannot prove every month/year above ground
        q=surf["value"] if surf else None
        r["mean_surface_pressure_hPa"]=q
        r["above_mean_surface"]=None if p is None or q is None else bool(p<q)
        r["accepted_for_comparison"]=bool(r["value"] is not None and r["valid_year_count"]==30 and (p is None or r["above_mean_surface"] is True))
    seasons=[]
    for s in sites:
        for v in URL:
            for p in ([None] if v=="pres" else LEVELS):
                a=[r for r in out if (r["id"],r["variable"],r["level_hPa"])==(s["id"],v,p)]
                if not a:continue
                assert len(a)==12
                for name,ix in SEASONS.items():
                    use=[a[i] for i in ix];ok=all(r["accepted_for_comparison"] for r in use)
                    seasons.append(dict(id=s["id"],variable=v,level_hPa=p,season=name,units=use[0]["units"],value=float(np.average([r["value"] for r in use],weights=DAYS[ix])) if ok else None,months_usable=sum(r["accepted_for_comparison"] for r in use)))
    writecsv(P/"upper_monthly.csv",out);writecsv(P/"upper_seasonal.csv",seasons)
    (P/"upper_provenance.json").write_text(json.dumps({"sources":sources,"site_sha":sha(P/"sites.json"),"rows":len(out),"season_rows":len(seasons),"usable_monthly":sum(r["accepted_for_comparison"] for r in out),"sampling":"nearest native 2.5 degree cell; day-weighted seasonal means; no interpolation; climatology model/reanalysis not site observations"},indent=2))
if __name__=="__main__":
    raw=pathlib.Path(sys.argv[1]).resolve();raw.mkdir(parents=True,exist_ok=True);read_archives(raw)
