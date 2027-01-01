import csv,json
from pathlib import Path
D=Path(__file__).resolve().parent; R=D.parents[1]; P=R/'parallel-r05/supply'
def read(p):return list(csv.DictReader(p.open(),delimiter='\t'))
def write(n,r):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=r[0],delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(r)
prior=read(P/'column-monthly.tsv'); now=read(D/'column-monthly.tsv');out=[]
for group in sorted(set(r['group'] for r in now)):
 old=[r for r in prior if r['group']==group and r['scenario']=='quarterday' and r['year']=='2']
 new=[r for r in now if r['group']==group and r['scenario']=='1.5h' and r['year']=='2']
 assert len(old)==len(new)==12
 v=lambda a,k:sum(float(r[k]) for r in a)
 old_open=float(old[0]['opening_mm']);old_end=float(old[-1]['closing_mm'])
 new_open=float(new[0]['opening_mm']);new_end=float(new[-1]['snow_mm'])+float(new[-1]['soil_mm'])
 out.append(dict(group=group,R05_year2_runoff_m3=v(old,'diagnostic_runoff_m3'),R06_year2_runoff_m3=v(new,'diagnostic_runoff_m3'),R05_year2_snow_mm=old[-1]['snow_mm'],R06_year2_snow_mm=new[-1]['snow_mm'],R05_annual_storage_change_mm=old_end-old_open,R06_annual_storage_change_mm=new_end-new_open,R06_annual_storage_periodic=abs(new_end-new_open)<.01,physical_reference=False))
write('R05-R06-comparison.tsv',out)
