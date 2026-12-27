"""Document source coverage & real-country comparison only; never convert a real-country value into LIVS acceptance."""
import csv,json,hashlib
from pathlib import Path
import numpy as np
P=Path('w135-hydro')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
sources=[]
for file,scope,use in [
 ('w129-air/profiles.npz','W129 local 1D periodic contact, 3.2km/14.4s, retained/donor/MC','NOT geographically indexed precipitation/runoff'),
 ('w129-air/audit-arrays.npz','W129 local independent audit','NOT rainfall / runoff'),
 ('w123-atmosphere/atmos-arrays.npz','W123 two dry 320-cell slabs, 2h, passive tracer','NOT seasonal precipitation / runoff; no hydrologic closure'),
 ('w135-hydro/source/W112-climate-comparison.npz','W112 D/G/GL 31,755 patch-cell seasonal P and global annual P only','Use precip ratios only as separate sensitivity proxy, NOT runoff'),
 ('w134-hydro/source/seasonal-water.npz','W109/L historical 4×300×600 seasonal land-water fields','Only actual gridded runoff input recovered in this audit')]:
 x=np.load(file);sources.append(dict(path=file,sha256=sha(file),scope=scope,usage=use,arrays={k:list(x[k].shape) for k in x.files}))
(P/'source-audit.json').write_text(json.dumps(sources,indent=2,ensure_ascii=False))
old=list(csv.DictReader(open('w134-hydro/country-seasonal-water.csv')))
pop={q['country_id']:q for q in csv.DictReader(open('w132-country/country-177-water-demand-and-conditions.csv'))}
# FAO AQUASTAT Survey 2008 table 44 (long-term annual averages; historical and broad reference)
refs={'P143':('Oman',62,1400,309500),'P144':('United Arab Emirates',78,150,83600),'P145':('Kuwait',121,0,17818),'P146':('Qatar',80,56,11000),'P147':('Palestinian territories',402,812,6020)}
rows=[]
for cid,(name,prec,renew,refarea) in refs.items():
 q=[z for z in old if z['country_id']==cid];area=float(pop[cid]['W131_design_land_km2'])
 depths={k:sum(float(z[k]) for z in q)/(area*1000) for k in ['land_precip_m3','land_evap_m3','generated_m3','land_storage_delta_m3']}
 ratio=depths['land_precip_m3']/prec
 rows.append(dict(country_id=cid,real_model=name,livs_area_km2=area,P_model_year_mm=depths['land_precip_m3'],E_model_year_mm=depths['land_evap_m3'],runoff_model_year_mm=depths['generated_m3'],storage_delta_model_year_mm=depths['land_storage_delta_m3'],runoff_P_fraction=depths['generated_m3']/depths['land_precip_m3'],FAO_2008_reference_long_term_annual_P_mm=prec,P_model_to_FAO_ratio=ratio,FAO_2008_IRWR_million_m3_per_year=renew,reference_area_km2_approx=refarea,reference_IRWR_mm_per_year=renew*1000/refarea,climate_status='MAJOR_CALIBRATION_BLOCKER' if ratio>=4 else 'UNVERIFIED',source='https://www.fao.org/4/i0936e/i0936e00.pdf#page=116'))
with (P/'five-country-reference-depths.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
